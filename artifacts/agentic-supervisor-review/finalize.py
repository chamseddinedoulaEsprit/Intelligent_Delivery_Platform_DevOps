"""Package the proposal after real isolated tests; assert live sources/DB unchanged."""
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];PORTAL=OUT/'proposed/devops_portal'
sys.path.insert(0,str(ROOT/'artifacts/evidence-consolidation-review'))
from prepare_review import protected
before=json.loads((OUT/'before.json').read_text())
after=protected()
assert before==after,'STOP: live source/database drift; do not claim unchanged'
results=json.loads((OUT/'full-results.json').read_text())
assert len(results)==3 and all(r['exit_code']==0 for r in results),'Full suite/checks must pass'
log=(OUT/'all-tests.log').read_text(encoding='utf-8')
m=re.search(r'Ran (\d+) tests in ([\d.]+)s',log)
assert m and 'OK (skipped=1)' in log
count=int(m[1]);assert count>=261
changes=[];diffs=[];migration=[]
allowed={'devops_portal/portal/settings.py','devops_portal/portal/urls.py',
         'devops_portal/delivery/templates/delivery/pipeline.html'}
for p in sorted(PORTAL.rglob('*')):
    if not p.is_file() or any(x in ('runtime','__pycache__') for x in p.relative_to(PORTAL).parts):continue
    rel='devops_portal/'+p.relative_to(PORTAL).as_posix();live=ROOT/rel
    old=live.read_bytes() if live.exists() else None;new=p.read_bytes()
    if old==new:continue
    if old is not None:assert rel in allowed,rel
    else:assert rel.startswith('devops_portal/supervisor/'),rel
    changes.append({'path':rel,'before':hashlib.sha256(old).hexdigest() if old is not None else None,
                    'after':hashlib.sha256(new).hexdigest()})
    # Preserve empty new package files in a git-compatible patch.
    if old is None and not new:
        delta='diff --git a/'+rel+' b/'+rel+'\nnew file mode 100644\nindex 0000000..e69de29\n'
    else:
        delta='diff --git a/'+rel+' b/'+rel+'\n'
        if old is None: delta+='new file mode 100644\n'
        delta+=''.join(difflib.unified_diff(old.decode('utf-8').splitlines(keepends=True) if old is not None else [],
            new.decode('utf-8').splitlines(keepends=True),fromfile='a/'+rel if old is not None else '/dev/null',tofile='b/'+rel))
    diffs.append(delta)
    if '/migrations/' in rel:migration.append(delta)
assert len([r for r in changes if r['before'] is not None])==3
(OUT/'integration-proposee.diff').write_text(''.join(diffs),encoding='utf-8',newline='\n')
(OUT/'migration-proposee.diff').write_text(''.join(migration),encoding='utf-8',newline='\n')
patch_checks=[]
for filename in ('integration-proposee.diff','migration-proposee.diff'):
    checked=subprocess.run(['git','-c','core.fsmonitor=false','apply','--check','--',str(OUT/filename)],
        cwd=ROOT,capture_output=True,text=True,shell=False)
    patch_checks.append({'file':filename,'exit_code':checked.returncode,'message':checked.stderr})
    assert checked.returncode==0,checked.stderr
(OUT/'patch-checks.json').write_text(json.dumps(patch_checks,indent=2),encoding='utf-8')
verification={'isolated_source':True,'live_source_and_sqlite_unchanged':True,'protected_entries':len(after),
    'tests_run':count,'tests_passed':count-1,'tests_skipped':1,'test_seconds':float(m[2]),
    'historical_tests':210,'new_tests':count-210,'migration_executed':False,'installation':False,
    'changes':changes,'phase':'proposal_only'}
(OUT/'verification.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
(OUT/'after.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
caps=json.loads((OUT/'capability-audit.json').read_text(encoding='utf-8'))
table='\n'.join('| '+r['analyzer']+' | '+r['role']+' | '+r['event']+' | '+', '.join(r['artifacts'])+' | '+
    r['configured_engine']+' | '+str(r['evidence_admissible'])+'/'+str(r['event_candidates'])+' | '+r['availability']+' |' for r in caps)
(OUT/'03-agent-registry.md').write_text('''# Rôles et catalogue fermé

[FAIT] Le registre est dérivé de `delivery.registry.SPECS`, sans duplication des moteurs. Tous les rôles comportent quatre capacités. Les comptes ci-dessous sont comptés sur les 95 couples événement/capacité historiques, en lecture seule. Ils mesurent l'admissibilité des preuves, PAS la disponibilité d'un modèle ni le nombre de fonctionnalités opérationnelles.

| ID | Rôle | Événement | Artefacts requis | Moteur configuré | Preuves admissibles / candidats | Disponibilité réelle |
|---|---|---|---|---|---:|---|
'''+table+'''

La fonction `supervisor.registry.registry()` expose pour chacune : analyzer_id, agent_role, description, required_artifacts, supported_events, input_contract, output_contract, engine, permissions, timeout, availability, limitations. Les types viennent de `delivery.evidence_contracts.CONTRACTS`. Les permissions exigent le propriétaire Django ; une demande d'analyse passe par la session exacte et le POST 8005 existant. La disponibilité ne devient jamais vraie par simple présence dans ce registre.

## Outils

| Outil | Service réutilisé / rôle | Effet de bord |
|---|---|---|
| inspect_pipeline | owned_pipeline + états persistés bornés | Aucun |
| inspect_evidence | inspect_evidence phase 1 | Aucun |
| list_capabilities | capabilities + registre dérivé | Aucun |
| get_job_logs | Artifact JOB_LOG admissible du pipeline | Aucun |
| get_commit_diff | Artifact GIT_DIFF admissible du pipeline | Aucun |
| inspect_incident_history | Artifact INCIDENT_HISTORY admissible | Aucun |
| get_existing_analysis / inspect_analysis_result | AnalysisRun autorisé, contrôles backend et preuves actuelles | Aucun ; pas de sync |
| request_authorized_analysis | request_step → submit_analysis → worker console → 8005 | POST utilisateur explicite, réservation unique |
| validate_findings / summarize | Barrières internes du plan ; collecte des résultats vérifiés | Écriture de la coordination uniquement |

Les arguments sont des identifiants dans le pipeline autorisé, jamais un chemin, une commande ou un token. Les outils d'analyse de preuves restent séparés des propositions de remédiation ; aucune proposition n'est exécutée.
''',encoding='utf-8')
files='\n'.join('| '+r['path']+' | '+('Modifié' if r['before'] else 'Ajouté')+' |' for r in changes)
(OUT/'07-diff.md').write_text('''# Diff proposé — non appliqué

[FAIT] Trois fichiers existants modifiés dans la copie seulement. Tous les ajouts sont sous `devops_portal/supervisor/`.

| Fichier | Opération |
|---|---|
'''+files+'''

`integration-proposee.diff` est le diff complet, y compris la migration. `migration-proposee.diff` est son extrait de migration pour validation séparée : ne pas appliquer les deux patches cumulativement. Les SHA256 avant/après figurent dans `verification.json`.

Les fichiers `supervisor/test_settings.py` et `schema_settings.py` sont des configurations explicites de tests en mémoire. L'application réelle doit utiliser `portal.settings`, jamais ces configurations. La migration `supervisor 0001` crée seulement Investigation et InvestigationStep et leurs contraintes ; aucune transformation historique.

Application au portail, sauvegarde, migration et redémarrage nécessitent une validation ultérieure. Aucune commande d'application n'a été exécutée.
''',encoding='utf-8')
(OUT/'06-tests.md').write_text(f'''# Tests réellement exécutés — copie isolée

[FAIT] {count} tests : {count-1} réussis, 1 ignoré ; durée {m[2]} s. Les 210 tests historiques sont conservés ; {count-210} tests nouveaux. L'ignoré concerne le symlink Windows déjà connu.

`all-tests.log` et `full-results.json` contiennent les résultats complets. `django-check.log` : aucun problème ; `migration-check.log` : aucune modification de schéma supplémentaire à générer.

## Reproduction PowerShell depuis la racine

```powershell
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\artifacts\\agentic-supervisor-review\\verify.py full
```

Le harnais utilise l'interpréteur existant et les sources sous `proposed/devops_portal`. Commande Django exécutée :

```text
manage.py test workflow console delivery supervisor --settings=supervisor.test_settings -v 2
```

Les tests utilisent SQLite en mémoire. `MIGRATION_MODULES={{'supervisor': None}}` crée les tables nouvelles via syncdb, sans exécuter la migration proposée. Les migrations historiques de Django/workflow/delivery s'exécutent uniquement sur cette base éphémère, jamais sur `runtime/portal.sqlite3`.

## Couverture vérifiée

- Authentification, accès direct A/B, propriétaire persistant, CSRF et refus des GET de soumission.
- Preuves manquantes, mauvais commit/provenance, extrait inventé, snapshot différent, contrôles backend absents.
- DAG, plafond de dix étapes, quinze appels, échéance, annulation, résultats partiels, absence de boucle de polling.
- Rejeu de request_key, réservation d'analyse unique, deux sessions, expiration/révocation, aucun remplacement par une autre session.
- Poste viewer refusé par l'autorité backend simulée ; aucun POST privilégié ajouté.
- Injection dans un log, outil inconnu, secret connu et sortie >64 Kio refusés.
- Désynchronisation 4.03 détectée sans modification de l'historique ni réexécution.
- LLM valide/invalide, outil inventé, modèle absent, autorisation manquante et repli déterministe, avec clients simulés.
- Parcours Git/runner simulé → plan → demande → worker existant → résultat vérifié → rendu Django.

## Limites des tests

Les réponses 8005 et LLM sont simulées. Aucun test réel de rôle contre 8005, aucune inférence Ollama, aucun score ML nouveau. Les tests web passent par le client Django, pas par un navigateur lancé sur le portail réel. Les scénarios sont des fixtures synthétiques explicites, jamais des données d'entraînement.

Les défauts du premier lot (types multiples dans le registre) et du test de worker (sauvegarde terminale omise par le test) ont été corrigés dans la copie. Le journal initial est conservé ; seul le lot final fait foi pour le diff.

Migration générée et cohérente avec les modèles, mais son application réelle n'a pas été testée : elle est interdite dans ce périmètre et reste à valider séparément. Les contentions multi-workers SQLite ne sont pas qualifiées comme garanties de production.
''',encoding='utf-8')
(OUT/'08-decision.md').write_text(f'''# Décision attendue

[FAIT] Prototype fonctionnel préparé et testé exclusivement dans la copie : {count-1} tests réussis, un ignoré. Aucun fichier du portail réel, moteur, authentification, runner ou serveur 8005 modifié. Les {len(after)} empreintes protégées, dont SQLite, correspondent exactement à l'état initial.

[INTERPRÉTATION] La proposition est adaptée à la poursuite d'une démonstration locale, sous revue du diff et de la migration distincte. Elle n'est pas une qualification de production ni une preuve de performance des modèles.

## Points à décider avant activation

1. Valider les trois points d'intégration et les fichiers nouveaux du diff complet.
2. Valider séparément `supervisor 0001`, après sauvegarde et selon un protocole d'application approuvé.
3. Conserver l'assistance LLM désactivée par défaut. Son activation éventuelle exige `SUPERVISOR_LLM_ENABLED=True`, un modèle installé et une autorisation personnelle valide ; aucun pull automatique.
4. Accepter le plafond de 120 s de coordination : les jobs backend déjà demandés peuvent durer davantage et ne sont pas annulés automatiquement.
5. Traiter la réconciliation de l'ancienne analyse 4.03 dans une demande séparée ; ne pas la relancer.

## Limites explicites

- 3.06 reste indisponible faute de connecteur sûr ; la plateforme ne prétend pas disposer de seize moteurs vérifiés.
- Les preuves importées restent des assertions, les simulations restent étiquetées comme telles.
- La vérification indépendante de l'extrait 1.01 ne démontre pas la causalité ; les autres validations métier reposent sur les validateurs backend existants.
- Le conseil LLM propose seulement un ordre parmi les analyses admissibles ; aucune synthèse LLM libre ni exécution autonome. La synthèse finale reste déterministe et traçable.
- Ollama non confirmé lors de la consultation locale ; le mode déterministe fonctionne sans lui.
- Budget temporel vérifié aux frontières des appels, sans préemption dure d'une opération OS/SQLite bloquée.
- Le superviseur ne synchronise pas les résultats historiques : le contrôle explicite existant du portail reste nécessaire. Un résultat désynchronisé est signalé, jamais promu ou resoumis.
- Aucun benchmark de charge multi-utilisateur ni qualification multi-workers ; aucune promesse de production.

STOP après cette proposition. Ni application au portail, ni migration applicative, ni connecteur externe, ni phase suivante.
''',encoding='utf-8')
(OUT/'README.md').write_text(f'''# Phase 2 — Supervisor Agent : proposition isolée

[FAIT] Préparée le 20 octobre 2026 (Africa/Tunis). **Non appliquée au portail.**

- Phase 1 vérifiée : six empreintes, SQLite, 86 artefacts.
- Quatre rôles logiques et seize capacités existantes enregistrées.
- Investigation déterministe bornée, preuves contrôlées, demandes d'analyse explicitement autorisées.
- Interface minimale Django et assistance de priorité LLM facultative avec repli.
- **{count} tests : {count-1} réussis, 1 ignoré.**
- **Trois fichiers existants proposés à modification ; deux modèles nouveaux et une migration non exécutée.**
- Portail réel et base inchangés ; anomalie 4.03 conservée.

Lire dans l'ordre : [audit](01-audit.md), [architecture](02-architecture.md), [registre](03-agent-registry.md), [contrats](04-supervisor-contracts.md), [parcours](05-workflow.md), [tests](06-tests.md), [fichiers/diff](07-diff.md), [décision](08-decision.md).

Diff complet : [integration-proposee.diff](integration-proposee.diff). Extrait de migration à valider séparément : [migration-proposee.diff](migration-proposee.diff). Les deux ne sont pas à appliquer cumulativement.

Preuves : `verification.json`, `phase1-gate.json`, `capability-audit.json`, `ollama-availability.json`, `all-tests.log`, `manifest-sha256.json`.

Validation attendue avant toute application. Prototype consultatif ; aucune exécution de remédiation.
''',encoding='utf-8')
manifest={}
for p in sorted(OUT.iterdir()):
    if p.is_file() and p.name!='manifest-sha256.json':manifest[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
for r in changes:manifest['proposed/'+r['path']]=r['after']
(OUT/'manifest-sha256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps({k:verification[k] for k in ('tests_run','tests_passed','tests_skipped','new_tests','live_source_and_sqlite_unchanged')}))
print('Files proposed:',len(changes),'including 3 existing files; migration not executed.')
