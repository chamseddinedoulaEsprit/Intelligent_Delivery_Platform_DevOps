"""Package only the tested isolated proposal; never apply its patch."""
import difflib, hashlib, json, re, sqlite3, subprocess, sys
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];P=OUT/'proposed'
sys.path.insert(0,str(ROOT/'artifacts/evidence-consolidation-review'))
from prepare_review import protected
def sha(data):return hashlib.sha256(data).hexdigest()
def write(name,data):(OUT/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')

def main():
    log=(OUT/'all-tests.log').read_text(encoding='utf-8')
    match=re.search(r'Ran (\d+) tests in ([0-9.]+)s',log)
    assert match and int(match[1])==311 and 'OK (skipped=1)' in log
    checks=json.loads((OUT/'full-results.json').read_text())
    assert len(checks)==3 and all(x['exit_code']==0 for x in checks)
    assert 'No changes detected' in (OUT/'migration-check.log').read_text()
    before=json.loads((OUT/'before.json').read_text());after=protected()
    assert before==after,'Live portal drift: stop before issuing approval report'
    write('after.json',after)
    changes=[];patches=[];migrations=[]
    for path in sorted((P/'devops_portal').rglob('*')):
        if not path.is_file() or any(x in ('runtime','__pycache__','.git','.venv','staticfiles') for x in path.relative_to(P).parts):continue
        rel=path.relative_to(P).as_posix();actual=ROOT/rel
        old=actual.read_bytes() if actual.exists() else None;new=path.read_bytes()
        if old==new:continue
        changes.append({'path':rel,'before':sha(old) if old is not None else None,'after':sha(new)})
        delta=f'diff --git a/{rel} b/{rel}\n'
        if old is None:
            delta+='new file mode 100644\n'
            if not new:delta+='index 0000000..e69de29\n'
        if new or old is not None:
            delta+=''.join(difflib.unified_diff(old.decode().splitlines(keepends=True) if old is not None else [],new.decode().splitlines(keepends=True),fromfile='a/'+rel if old is not None else '/dev/null',tofile='b/'+rel))
        patches.append(delta)
        if '/migrations/' in rel:migrations.append(delta)
    allowed={'devops_portal/portal/settings.py','devops_portal/portal/urls.py',
        'devops_portal/workflow/pipeline_models.py','devops_portal/delivery/registry.py',
        'devops_portal/delivery/evidence_contracts.py','devops_portal/delivery/templates/delivery/base.html',
        'devops_portal/delivery/templates/delivery/pipeline.html','devops_portal/supervisor/tools.py',
        'devops_portal/supervisor/services.py','devops_portal/supervisor/templates/supervisor/detail.html'}
    assert {x['path'] for x in changes if x['before']}==allowed
    (OUT/'integration-proposee.diff').write_bytes(''.join(patches).encode())
    (OUT/'migrations-proposees.diff').write_bytes(''.join(migrations).encode())
    patch_checks=[]
    for name in ('integration-proposee.diff','migrations-proposees.diff'):
        p=subprocess.run(['git','-c','core.fsmonitor=false','apply','--check','--',str(OUT/name)],cwd=ROOT,shell=False,capture_output=True,text=True)
        patch_checks.append({'file':name,'exit_code':p.returncode,'stderr':p.stderr})
        assert p.returncode==0,p.stderr
    write('patch-checks.json',patch_checks)
    db=sqlite3.connect((ROOT/'devops_portal/runtime/portal.sqlite3').as_uri()+'?mode=ro',uri=True)
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    counts={name:db.execute('SELECT COUNT(*) FROM '+name).fetchone()[0] for name in ('delivery_artifact','delivery_analysisrun')}
    assert counts=={'delivery_artifact':86,'delivery_analysisrun':95}
    assert not db.execute("SELECT name FROM sqlite_master WHERE name LIKE 'ci_integration_%'").fetchall()
    assert not db.execute("SELECT name FROM django_migrations WHERE app='ci_integration' OR (app='workflow' AND name LIKE '0003%') OR (app='delivery' AND name LIKE '0002%')").fetchall()
    db.close()
    live=json.loads((OUT/'live-import-result.json').read_text())
    assert live['other_owner_404'] and live['same_import_on_replay'] and live['backend_calls']==0
    assert live['supervisor_status']=='BLOCKED' and live['supervisor_summary']['collection']['access_refused'][0]['code']=='http_403'
    table='\n'.join(f"| `{x['path']}` | {'Modifié' if x['before'] else 'Nouveau'} |" for x in changes)
    write('verification.json',{'changes':changes,'tests':311,'passed':310,'skipped':1,'failed':0,
        'duration_seconds':float(match[2]),'historical_tests':261,'new_tests':50,
        'live_source_and_database_hashes_unchanged':True,'protected_hashes':len(before),
        'historical_counts':counts,'sqlite_integrity':'ok','foreign_key_errors':0,
        'phase3_migrations_applied_to_real_portal':False,'phase4_started':False,
        'patch_checks':patch_checks,'decision':'PROPOSITION VALIDABLE POUR PILOTE LOCAL; DIAGNOSTIC REEL NON VALIDE FAUTE DE LOGS'})
    report=f'''# Phase 3 — Real DevOps Integration : rapport final de proposition

21 octobre 2026 · démonstration locale Windows · prototype consultatif.

**[INTERPRÉTATION] Proposition validable pour un pilote local, avec collecte
réelle partielle. Le diagnostic de la cause réelle n'est pas validé : le log
GitHub est inaccessible (HTTP 403). Aucune application autorisée implicitement.**

## État du portail réel

[FAIT] Portail et SQLite inchangés : comparaison exacte de {len(before)}
empreintes protégées avant/après. Les 86 artefacts et 95 analyses historiques
restent identiques. Intégrité SQLite `ok`, zéro erreur de clé étrangère.
Aucune table ou migration CI ajoutée au portail réel. Backend 8005,
16 moteurs d'analyse et runner inchangés, y compris dans le diff proposé.
L'anomalie historique 4.03 n'a pas été réexécutée. Aucune installation,
aucun entraînement, aucun code du dépôt public exécuté, aucune phase 4.

## Résultat réel du pilote

[FAIT] Source accessible : GitHub Actions public, après vérification de
l'indisponibilité d'une source Jenkins exploitable. Le scénario utilise
`actions/hello-world-javascript-action`, run `24355267857`, tentative 1,
commit `bac7286622589a3ef9f1be674c72890339d35a94`.

- Clone Git complet dans `live-check/public-repository`, sans checkout ni
  exécution de son code. Commit vérifié par le GitReader sécurisé existant.
- Import dans `live-check/isolated.sqlite3`, exclusivement : PipelineRun
  OBSERVED_IMPORT, état FAILED, job `71120441823` (Lint Codebase).
- Début du job : 2026-04-13 16:43:22 UTC ; fin : 16:45:12 UTC ; durée
  calculée à partir de ces horodatages : **110 secondes**.
- Aucune commande locale ; code de sortie inconnu, conservé null ; aucun
  DAG déduit de l'ordre des jobs. La durée globale utilise les horodatages
  disponibles, pas un chronométrage local du pipeline distant.
- Artefacts admissibles : JOB_TIMINGS et PIPELINE_HISTORY, avec enveloppe
  versionnée et SHA256. Historique limité à la tentative importée.
- Logs : **HTTP 403**. Aucun JOB_LOG fabriqué, aucune tentative de contourner
  les permissions. Rapport JUnit : **absent**.
- Investigation de l'échec : **BLOCKED**, avec refus 403 distinct des preuves
  manquantes et aucune cause confirmée.
- Investigation des livraisons : **WAITING_APPROVAL**, étape 4.04 proposée
  sur les données disponibles. Aucun appel d'analyse ni inférence réelle.
- Rejeu identique : même import, aucun doublon. Autre propriétaire : 404.

Preuve : [résultat réel](live-import-result.json). Les mesures de durée
`verification_duration_seconds` concernent la reprise du contrôle local,
pas la durée du téléchargement initial. Aucun temps initial non mesuré
n'est présenté comme une mesure.

## Architecture et garanties proposées

Le propriétaire lie un Repository REAL déjà validé à un dépôt public.
L'import vérifie l'identité numérique distante, le SHA local, les IDs de
run/tentative/job et les dates. Les écritures sont atomiques et immuables.
La liaison du dépôt est déclarative ; vérifier un commit ne prouve pas
l'origine exclusive de tout le dépôt, qui peut être un fork.

CIConnection et CIImport apportent l'unicité de la liaison et de la
tentative. Le numéro distant de tentative est conservé dans le reçu ; chaque
snapshot a ses JobRun locaux attempt=1, sans écrasement de tentative passée.
L'état du pipeline décrit la conclusion distante ; la complétude de collecte
est un diagnostic séparé, elle ne change pas un échec distant en succès.

Les artefacts passent les contrats existants. CI_TEST_REPORT distingue un
rapport JUnit d'une observation de reruns : il ne rend pas 1.04 admissible.
Les quatre rôles et les seize capacités du Supervisor sont réutilisés.
Seuls ses adaptateurs de lecture et l'affichage reçoivent les diagnostics
de collecte ; aucune politique d'autorisation n'est affaiblie.

La synthèse distingue : preuves stockées, absence/expiration, refus HTTP,
autres erreurs de collecte, capacité indisponible, étape en attente
d'autorisation, investigation bloquée et résultat partiel. Les résultats
validés sur fixtures ne deviennent pas des causes réelles confirmées.

## Sécurité du transport et des secrets

- GET uniquement ; nom owner/repo validé et chemins d'API fermés. Pas d'URL
  libre, de shell, de déclenchement ou annulation de CI externe.
- API JSON sans redirection. Téléchargements : une redirection HTTPS vers
  une famille explicite de stockages GitHub, aucun jeton transmis au stockage.
- 32 requêtes maximum, budget de collecte 90 s, timeout réseau au plus 8 s,
  contrôles entre lectures. Une lecture bloquante peut dépasser le budget
  global jusqu'à son timeout : ce n'est pas une préemption OS dure.
- 20 jobs maximum, listes d'artefacts limitées à 60, logs 64 Kio,
  réponse JSON/ZIP 1 Mio, archives bornées sans extraction sur disque,
  DTD/entités XML et traversées de chemins refusées.
- Jeton GitHub personnel facultatif, Actions en lecture, utilisé uniquement
  pour la demande. Aucune persistance dans session, SQLite, artefacts, reçus
  ou journaux. Le client ne lit aucun jeton partagé de l'environnement.
- Détection des valeurs connues et motifs de secrets avant persistance ;
  cette détection ne garantit pas de reconnaître tout secret arbitraire.

[FAIT] Le test réel était anonyme. Le chemin authentifié et la non-transmission
du jeton sont testés avec un transport simulé. Aucun jeton personnel réel n'a
été utilisé. L'accès effectif aux logs avec permission reste à vérifier.

## Tests exécutés sur la copie isolée

**[FAIT] 311 tests : 310 réussis, 1 ignoré, 0 échec, 0 erreur ;
durée {match[2]} secondes.** Soit 261 tests historiques et 50 tests nouveaux.
Le test ignoré concerne le privilège de création de symlink sous Windows.
`check` ne signale aucun problème ; `makemigrations --check --dry-run`
retourne `No changes detected`.

Les tests couvrent isolation A/B, droits avant réseau, CSRF, idempotence,
nouvelle tentative, absence d'exécution locale, commit erroné, mauvaise
tentative/job, contenu sensible, pagination, limites, HTTP 403/429,
timeouts, redirections, jeton non transmis au stockage, ZIP/XML, provenance,
rapport attribué au mauvais job, états du Supervisor et résultat partiel.
Un jeton synthétique est recherché dans toutes les tables du test après une
erreur contrôlée : absent de SQLite et de la réponse de débogage.

Le parcours avec log et JUnit disponibles est **synthétique et étiqueté**,
utilise un vrai dépôt Git temporaire et les services Django. La soumission
explicite autorisée réutilise le dispatcher existant ; aucun accès réel 8005
n'est invoqué pendant ces tests. Le test réel, lui, conserve le refus 403.

La page Django a été vérifiée avec `Client(HTTP_HOST='localhost')`.
Les ALLOWED_HOSTS de production n'ont pas été élargis. Ce contrôle n'est
pas une validation visuelle manuelle dans un navigateur.

Preuves : [suite complète](all-tests.log), [résultats des commandes](full-results.json),
[tests ciblés](ci-tests.log), [précondition phase 2](phase2-gate.json).

## Migrations et diff

Trois migrations proposées : CI 0001 (deux tables nouvelles), delivery 0002
(choix CI_TEST_REPORT), workflow 0003 (champ command_id vide admissible
uniquement pour l'observation). Les deux dernières sont des **no-op SQLite**.
Aucune donnée historique transformée.

[Migration et retour arrière](04-migrations-and-rollback.md),
[SQL et plan](migration-review.json).

**[FAIT] `git apply --check` réussit pour le diff complet et l'extrait des
migrations. Aucun patch appliqué au portail réel.** L'extrait est inclus
dans le diff complet : ne pas appliquer les deux cumulativement.

- [Diff complet](integration-proposee.diff)
- [Migrations seules, pour inspection](migrations-proposees.diff)
- [Contrôle des patches](patch-checks.json)
- [Fichiers et empreintes avant/après](verification.json)

| Fichier | Opération proposée |
|---|---|
{table}

## Reproduction depuis la racine du projet

```powershell
& .\\devops_portal\\.venv\\Scripts\\python.exe -B artifacts/real-devops-integration-review/verify.py full
& .\\devops_portal\\.venv\\Scripts\\python.exe -B artifacts/real-devops-integration-review/review_migrations.py
& .\\devops_portal\\.venv\\Scripts\\python.exe -B artifacts/real-devops-integration-review/live_check.py --resume
git -c core.fsmonitor=false apply --check -- artifacts/real-devops-integration-review/integration-proposee.diff
```

`--resume` utilise la collecte réelle déjà conservée et vérifie le parcours
local sans relancer la collecte. Le script sans cette option prépare un
nouvel essai uniquement dans un dossier isolé vide ; il refuse d'écraser
les preuves existantes. La base isolée contient des sessions de test :
ne pas la publier. Aucun environnement virtuel supplémentaire n'est requis.

## Limites restantes et décision

- Le pilote n'apporte pas encore un diagnostic réel d'échec : log refusé,
  JUnit absent, aucune cause identifiable démontrée. Fournir une autorisation
  GitHub Actions de lecture sur un run avec logs encore disponibles est le
  prérequis du prochain essai ; ne pas transmettre le jeton dans le chat.
- L'import est un snapshot immuable : un import partiel n'est pas enrichi
  automatiquement lors d'un rejeu. Le rafraîchissement explicite des preuves
  appartient à une proposition ultérieure ; ne pas supprimer l'historique.
- Dépôts publics, tentatives terminées, jusqu'à 20 jobs. Pas de CI privée,
  synchronisation continue, découverte universelle des rapports JUnit ou DAG.
- La détection de rapport exige `junit-job-<job_id>`. Aucun rapport d'une autre
  tentative n'est attribué sur la seule ressemblance de son nom de test.
- Git local complet requis dans une racine autorisée ; aucun clone depuis
  l'interface. La préparation Git du pilote est un script de revue distinct.
- USER_IMPORT/user_claim reste l'origine conservatrice du contrat v1,
  avec producteur API et référence explicites ; pas d'attestation indépendante.
- Ollama non confirmé, 3.06 indisponible, historique 4.03 désynchronisé.
- Import synchrone borné, sans validation de charge multi-utilisateur.
  Les refus réseau et de contrat sont préférés à des résultats inventés.

Les stratégies SonarQube, Docker, Kubernetes, Prometheus, Grafana et couverture
restent documentées dans [l'architecture](02-architecture.md), sans implémentation.

**STOP : dossier de proposition terminé. Attendre l'approbation du diff et
des migrations avant toute application ; phase 4 non commencée.**
'''
    (OUT/'rapport-final.md').write_text(report,encoding='utf-8')
    (OUT/'README.md').write_text('''# Phase 3 — proposition isolée, non appliquée

[Rapport final et décision](rapport-final.md) · [Audit conservé](01-audit.md) ·
[Architecture](02-architecture.md) · [Contrats](03-collection-contracts.md) ·
[Migrations et restauration](04-migrations-and-rollback.md).

311 tests : 310 réussis, 1 ignoré. Import GitHub réel vérifié ; logs HTTP 403,
JUnit absent, cause inconnue. Supervisor explicite ces limites et propose
4.04 uniquement sur les observations disponibles, sous autorisation.

Portail réel inchangé. Lire le rapport avant toute approbation.
Diff complet : `integration-proposee.diff`. L'extrait des migrations
est inclus dans le diff complet et ne doit pas être appliqué en plus.
''',encoding='utf-8')
    manifest={}
    for path in OUT.iterdir():
        if path.is_file() and path.name!='manifest-sha256.json':manifest[path.name]=sha(path.read_bytes())
    for item in changes:manifest['proposed/'+item['path']]=item['after']
    write('manifest-sha256.json',manifest)
    print(json.dumps({'files':len(changes),'modified':len(allowed),'tests':311,'passed':310,'skipped':1,
        'patch_check':'ok','real_portal_unchanged':True,'report':'rapport-final.md'}))

if __name__=='__main__':main()
