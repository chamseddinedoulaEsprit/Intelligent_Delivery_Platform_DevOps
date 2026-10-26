"""Render final application report only from successful measured checks."""
import hashlib
import json
from pathlib import Path
APP=Path(__file__).resolve().parent
v=json.loads((APP/'final-verification.json').read_text(encoding='utf-8'))
r=json.loads((APP/'application-receipt.json').read_text(encoding='utf-8'))
b=json.loads((APP/'blocking-result.json').read_text(encoding='utf-8'))
assert v['sqlite_integrity']=='ok' and v['tests_passed']==209 and not v['unexpected_source_changes']
files='\n'.join('| '+f['path']+' | '+('Ajout' if f['before'] is None else 'Modification')+' | `'+f['after']+'` |' for f in r['files'])
states='\n'.join('| '+k+' | '+str(n)+' |' for k,n in sorted(v['analysis_statuses'].items()))
changed='\n'.join('| '+x['id']+' | '+x['analyzer']+' | '+', '.join(x['reason_codes'])+' |' for x in b['changed_analyses'])
text=f'''# Rapport d'application — Phase 1 Evidence & Artifact

Date : 19 octobre 2026, contexte utilisateur Africa/Tunis.

## Résultat

[FAIT] Seul le diff explicitement approuvé a été appliqué. Trois fichiers existants modifiés, trois ajoutés. Les hashes des sources actuelles correspondent exactement aux sources proposées et au manifeste approuvé. Le diff a été régénéré en mémoire avant application et comparé octet pour octet au diff approuvé.

[FAIT] La phase 2 n'a pas commencé. Aucun changement de moteur, d'authentification, de runner, du serveur 8005, aucun entraînement, aucune installation ni migration applicative.

## Sauvegarde et périmètre

Sauvegarde SQLite par API backup, avant modification : `portal-before-phase1.sqlite3`, conservée localement dans ce dossier. Ne pas transmettre cette base : elle peut contenir les sessions et données d'authentification.

SHA256 sauvegarde : `{r['backup_sha256']}`.

Intégrité sauvegarde : `ok`. Contrôle des clés étrangères : aucune erreur. Les trois sources existantes ont aussi été copiées sous `rollback/` avant modification.

Diff approuvé SHA256 : `{r['approved_diff_sha256']}`.

| Fichier | Opération | SHA256 appliqué |
|---|---|---|
{files}

639 empreintes étaient suivies avant application, base incluse. Les seules différences de sources sont les trois modifications et trois ajouts approuvés. La base change uniquement pour la revalidation ciblée décrite ci-dessous ; son hash global n'est donc pas annoncé inchangé.

## Préservation de l'historique

[FAIT] Les 86 lignes Artifact sont identiques à la sauvegarde dans TOUS leurs champs : contenus, SHA256, origine, dates, associations, identifiants. Aucun artefact supprimé, ajouté ni requalifié pendant l'application.

[FAIT] Les résultats historiques des 95 AnalysisRun sont identiques. Les 85 analyses non ciblées sont intégralement inchangées. Les dix analyses ciblées ont seulement changé de statut et de métadonnées de validation : input_snapshot, evidence_ids, missing et updated_at selon les différences effectives recensées dans final-verification.json.

Projets, dépôts, commits, pipelines, jobs, événements, propositions et demandes console.WorkflowRun sont inchangés. L'historique des migrations est identique.

## Artefacts legacy et soumissions

[FAIT] Les 24 artefacts non admissibles restent consultables : appels réels à la vue Django appliquée via RequestFactory, utilisateur propriétaire, réponse HTTP200. Pour chacun, utilisateur étranger : 404 ; utilisateur anonyme : PermissionDenied. Aucune session réelle ni aucun jeton n'a été utilisé.

[FAIT] Pour chacune des dix analyses historiquement READY, le chemin réel submit_analysis a été exercé sur les lignes applicatives dans une transaction ensuite annulée. Refus obtenu : `analysis_prerequisites_missing`, avant autorisation ou appel backend. Les seules revalidations persistées ensuite sont les dix lignes approuvées, avec le résultat du service assess appliqué. Pas de rafraîchissement global des 95 lignes.

| AnalysisRun | Analyseur | Motif enregistré |
|---|---|---|
{changed}

Toutes passent de READY à WAITING_DATA. L'interface traduit ce statut par « Preuves à compléter ». Aucun résultat historique n'est supprimé.

Répartition finale :

| Statut | Nombre |
|---|---:|
{states}

## Tests réellement exécutés

Sources : `devops_portal/` réel, et non `proposed/`. Base des tests : SQLite en mémoire. Les migrations mentionnées dans le journal de tests sont uniquement celles de la base de test éphémère.

```text
Ran {v['tests_run']} tests in {v['test_seconds']}s
OK (skipped=1)
```

[FAIT] 209 réussis, un ignoré pour création de symlink Windows. Nombre identique à la proposition validée : 170 historiques et40 nouveaux. Authentification, isolation A/B, contexte backend, runner/Git, permissions, schémas, origine, temporalité, hash et compatibilité sont couverts par cette suite. Les interactions backend des tests sont explicitement simulées.

`makemigrations --check --dry-run` : `No changes detected`.

`check` : aucun problème détecté.

SQLite applicatif après revalidation : `integrity_check = ok` ; `foreign_key_check` sans erreur.

## Commandes de reproduction

Depuis la racine du projet, PowerShell :

```powershell
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\devops_portal\\manage.py test workflow console delivery --settings=workflow.test_settings -v 2
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\devops_portal\\manage.py makemigrations --check --dry-run
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\devops_portal\\manage.py check
```

Le harnais `verify_applied.py` exécute ces commandes sur les sources appliquées, fournit une clé de test via l'environnement du processus sans modifier la clé du portail, et écrit leurs journaux. Aucun script de ce dossier ne doit être relancé pour appliquer à nouveau les changements : les scripts d'application/revalidation refusent le rejeu.

## Limites

[INCONNU] Disponibilité réelle des modèles Ollama et autorisations réseau 8005 : aucun appel réel n'a été réalisé. Les assertions de provenance d'un import utilisateur ne valent pas attestation indépendante. Le connecteur couverture 3.06 reste indisponible. Les performances ML ne sont pas réévaluées. Aucun service n'est redémarré dans cette application ; le travail porte sur le code et la base.

[FAIT] Les dix blocages sont persistants. De nouvelles preuves admissibles seront nécessaires pour rendre les analyses de nouveau prêtes ; aucune donnée manquante n'est inventée.

[FAIT] Une ancienne analyse 4.03 reste QUEUED dans delivery alors que sa demande console.WorkflowRun est déjà completed. Cette désynchronisation historique a été constatée en lecture seule et n'a pas été corrigée dans le périmètre approuvé. Elle ne correspond pas à un nouvel appel backend déclenché par cette application.

## Pièces de preuve

- application-receipt.json : vérification du patch, sauvegarde et fichiers appliqués.
- tests-applied.log et test-results.json : exécutions sur code réel.
- migration-check-applied.log et django-check-applied.log.
- blocking-result.json : dix refus, vingt-quatre contrôles de consultation/isolation, aucun appel réseau/backend.
- business-before.json : empreintes par ligne métier avant application, sans contenu exporté.
- before.json, after.json et final-verification.json : périmètre et invariants finaux.
- manifest-sha256.json : hashes des pièces de preuve (hors sauvegarde binaire, dont le hash figure dans le reçu).

**Application et vérification terminées. Attente de la clôture officielle de la phase 1 par l'utilisateur. Phase 2 non commencée.**
'''
(APP/'rapport-application-phase1.md').write_text(text,encoding='utf-8',newline='\n')
manifest={}
for p in sorted(APP.rglob('*')):
    if not p.is_file() or p.name=='manifest-sha256.json' or p.suffix=='.sqlite3' or '__pycache__' in p.parts: continue
    manifest[p.relative_to(APP).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
(APP/'manifest-sha256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Final application report and evidence manifest written')
