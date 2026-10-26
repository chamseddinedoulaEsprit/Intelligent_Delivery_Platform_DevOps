"""Build the final receipt only from completed, successful application checks."""
import json
import re
from preflight import APP, ROOT, sha, dump

gate = json.loads((APP / 'preflight.json').read_text())
receipt = json.loads((APP / 'application-receipt.json').read_text())
history = json.loads((APP / 'history-verification.json').read_text())
reads = json.loads((APP / 'live-read-verification.json').read_text())
tests = json.loads((APP / 'test-results.json').read_text())
log = (APP / 'tests-applied.log').read_text(encoding='utf-8')
match = re.search(r'Ran (\d+) tests in ([0-9.]+)s', log)
assert match and int(match[1]) == 261 and 'OK (skipped=1)' in log
assert len(tests['checks']) == 3 and all(c['exit_code'] == 0 for c in tests['checks'])
assert receipt['migration_applied'] and len(receipt['applied_files']) == 20
assert history['historical_business_rows_unchanged'] and not history['unexpected_source_changes']
assert len(reads['blocked_analyses']) == 10 and reads['inadmissible_artifacts_still_readable'] == 24
assert 'No changes detected' in (APP / 'final-model-check.log').read_text(encoding='utf-8')
assert '[X] 0001_initial' in (APP / 'showmigrations.log').read_text(encoding='utf-8')
files = '\n'.join(
    f"| `{f['path']}` | {'Modifié' if f['before'] else 'Ajouté'} | `{f['after']}` |"
    for f in receipt['files'])
text = f"""# Application de la phase 2 — Agentic AI Supervisor

Date : 20 octobre 2026. Cible : portail Django local Windows.

**Décision : VALIDABLE pour le prototype local, sous validation finale de l'utilisateur.**

[FAIT] Le diff autorisé a été appliqué au portail réel. La migration
`supervisor.0001_initial` est exécutée. Les tests portent sur ces sources
appliquées, avec une base de test distincte en mémoire.
La phase 3 n'a pas été commencée.

## Contrôles préalables et périmètre

[FAIT] `preflight.py` a vérifié le manifeste de la proposition, les préimages
des fichiers, les empreintes des six fichiers de phase 1 et les empreintes
protégées du portail. Les deux diffs ont été régénérés et comparés octet par
octet ; `git apply --check` a réussi.

Le diff complet comprend exactement **20 fichiers : 3 modifiés, 17 ajoutés**.
Les fichiers existants modifiés sont `portal/settings.py`, `portal/urls.py`
et `delivery/templates/delivery/pipeline.html`. Les ajouts sont uniquement
dans `devops_portal/supervisor/`. Les octets appliqués correspondent aux
versions approuvées. Le diff de migration est un extrait du diff complet,
pas un second patch cumulatif.

[FAIT] Aucun changement dans le backend 8005, les moteurs d'analyse,
l'authentification existante, le runner ou `delivery_agents/operations.py`.
Aucune installation ni opération d'entraînement. Aucun redémarrage de
service effectué dans cette application.

Preuves : [précontrôle](preflight.json), [reçu et empreintes avant/après](application-receipt.json),
[contrôle après application](history-verification.json).

## Sauvegarde et migration

[FAIT] Sauvegarde SQLite créée par l'API de backup avant modification :
`portal-before-phase2.sqlite3`, conservée localement dans ce dossier.
SHA256 : `{gate['backup_sha256']}`.

Une restauration vers `restore-rehearsal.sqlite3`, distincte de la base
applicative, a été exécutée : mêmes schémas et mêmes empreintes de toutes
les lignes, `integrity_check=ok`, aucune erreur de clé étrangère.
Les deux fichiers SQLite contiennent des données privées de session :
ils ne sont pas destinés au partage. Les trois sources précédentes sont
conservées sous `rollback/`.
La [procédure de restauration](restauration.md) distingue l'essai isolé
réalisé d'un retour arrière applicatif qui nécessiterait une nouvelle autorisation.

[FAIT] Le SQL et le plan ont été inspectés avant exécution. Le plan ne
contenait que `supervisor.0001_initial`. Cette migration crée :

- `supervisor_investigation` ;
- `supervisor_investigationstep`.

Les contraintes ajoutées par Django entraînent des reconstructions SQLite
des seules tables Supervisor nouvellement créées et encore vides. Aucun
schéma de table historique n'a été altéré ; aucune transformation de
données historiques.

[FAIT] Résultat : `[X] 0001_initial`, deux tables présentes ; intégrité
SQLite `ok`, zéro erreur de clé étrangère. Les modèles passent `check` ;
`makemigrations --check --dry-run` retourne `No changes detected`.

Ajouts normaux de métadonnées Django : une migration enregistrée, deux
content types, huit définitions de permissions. **Aucun nouveau droit
attribué à un utilisateur ou à un groupe.**

Preuves : [SQL inspecté](migration.sql), [plan](applied-migration-plan.txt),
[exécution](migration-result.log), [état des migrations](showmigrations.log),
[contrôle des modèles](final-model-check.log).

## Préservation et contrôle des données réelles

[FAIT] Comparaison des schémas et empreintes de toutes les lignes avant/après :

- 86 artefacts identiques, contenus, origines et empreintes compris.
- 95 analyses historiques identiques.
- 10 analyses précédemment bloquées restent `WAITING_DATA` et refusées
  par les contrats de preuves.
- 24 artefacts non admissibles restent consultables.
- Utilisateurs, sessions, propriétaires, droits et autres données métier
  historiques inchangés.
- Aucune investigation de test enregistrée dans la base applicative.

[FAIT] `verify_live_reads.py` utilise le code appliqué avec la base réelle en
`mode=ro` et `query_only`, connexions réseau et soumissions interdites.
La page de préparation répond 200 au propriétaire et 404 à une autre
identité. L'ancienne analyse 4.03 reste `QUEUED` alors que son backend est
`completed` : le Supervisor signale `analysis_backend_desynchronization`,
retourne `usable=false` et ne la synchronise ni ne la soumet à nouveau.

Preuves : [historique](history-verification.json),
[lectures réelles et refus](live-read-verification.json).

## Tests sur le code appliqué

[FAIT] **261 tests : 260 réussis, 1 ignoré ; durée {match[2]} secondes.**
Le test ignoré concerne la création de symlink non disponible dans
l'environnement Windows. Aucun échec ni erreur.

La suite utilise `workflow.test_settings` : base en mémoire et migrations
réellement exercées, dont `supervisor.0001_initial`. Elle ne repose pas
uniquement sur les résultats précédents de la copie isolée.

Contrôles couverts :

- Isolation A/B, utilisateur anonyme, accès directs, CSRF et GET sans effet.
- Idempotence, clé rejouée et objectif incohérent, refus inter-pipeline.
- Jeton absent, rôle viewer refusé par l'autorité backend simulée,
  contexte expiré, deux sessions distinctes.
- Dépendances, dix étapes maximum, budget de quinze appels et expiration
  à 120 secondes ; erreur de transport et repli LLM bornés.
- Lecture seule des consultations ; demandes d'analyse explicites.
- Fonctionnement déterministe sans Ollama ; conseil LLM désactivé par défaut.
- Preuves invalides, provenance incorrecte, extraits inventés et contrôles
  manquants refusés ; résultats partiels conservés.
- Non-réexécution de l'analyse historique 4.03 ; annulation sans effet
  de remédiation ; outils inconnus et shell libre refusés.

### Parcours d'investigation testé

`test_end_to_end_failed_pipeline_results_and_django` vérifie :
pipeline de simulation échoué → investigation → étape fondée sur des
preuves → demande explicite autorisée → worker → résultat → réconciliation
explicite existante → synthèse → page Django présentant l'extrait
`AssertionError` et le statut prototype.

[FAIT] Les échanges backend de ce scénario sont simulés par les tests.
Il s'agit d'une vérification de l'intégration appliquée, **pas d'une
nouvelle exécution réelle de modèle via 8005 ou Ollama**.

Preuves : [journal complet](tests-applied.log), [commandes et résultats](test-results.json),
[Django check](final-django-check.log).

## Reproduction

Depuis la racine du dépôt, dans PowerShell :

```powershell
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\devops_portal\\manage.py test workflow console delivery supervisor --settings=workflow.test_settings -v 2
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\devops_portal\\manage.py makemigrations --check --dry-run
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\devops_portal\\manage.py showmigrations supervisor
```

Les scripts d'application et de précontrôle sont des reçus reproductibles
de procédure avec protections anti-rejeu ; **ne pas réappliquer le patch**.
Les vérifications historiques comparent l'état immédiatement après
intégration : après une utilisation normale de l'application, de nouvelles
données légitimes peuvent rendre cette comparaison stricte différente.

## Limites et vérifications humaines

[INTERPRÉTATION] Les contrôles permettent de proposer la clôture de cette
intégration locale. Ils ne qualifient pas le système pour la production.

- La CI externe et l'inférence réelle Ollama n'ont pas été validées ici.
- Le parcours visuel a été vérifié par le client de test Django, sans
  nouvelle session manuelle de navigateur.
- 3.06 reste indisponible faute de connecteur sécurisé.
- Les données de simulation restent des simulations ; les imports
  déclaratifs ne deviennent pas des preuves indépendantes.
- La synthèse est déterministe. Le conseil LLM optionnel ne fait que
  réordonner les capacités admissibles ; il ne déclenche aucune analyse.
- Le délai de coordination est contrôlé aux frontières des appels,
  sans préemption dure d'une opération OS ou SQLite bloquée. Une demande
  backend déjà autorisée peut finir après ce délai.
- L'annulation du Supervisor n'annule pas automatiquement un travail
  backend. La réconciliation de l'ancien cas 4.03 reste à autoriser
  séparément ; aucune relance automatique.
- Les validations de références ne prouvent pas une causalité métier.
  Aucune remédiation n'est exécutée.

À vérifier manuellement après prise en compte du code par le serveur :
ouvrir un pipeline avec son propriétaire, consulter la préparation
d'investigation, vérifier les preuves et limites affichées, puis tester
une demande explicite avec une autorisation personnelle si souhaité.

**STOP : attendre la validation finale de phase 2. Aucune phase 3 engagée.**

## Fichiers applicatifs et SHA256 après application

| Fichier | Opération | SHA256 |
|---|---|---|
{files}
"""
(APP / 'rapport-application-phase2.md').write_text(text, encoding='utf-8')
dump('decision.json', {
    'decision': 'VALIDABLE', 'scope': 'local prototype, phase 2 only',
    'tests': 261, 'passed': 260, 'skipped': 1, 'duration_seconds': float(match[2]),
    'migration': 'supervisor.0001_initial', 'integrity': 'ok',
    'historical_artifacts_unchanged': 86, 'historical_analyses_unchanged': 95,
    'blocked_analyses_preserved': 10, 'phase3_started': False,
    'final_user_validation_pending': True})
manifest = {}
for path in sorted(APP.rglob('*')):
    if (path.is_file() and '__pycache__' not in path.parts
            and path.name != 'manifest-sha256.json' and path.suffix != '.sqlite3'):
        manifest[path.relative_to(APP).as_posix()] = sha(path.read_bytes())
dump('manifest-sha256.json', manifest)
print('Final report and manifest written. Decision: VALIDABLE (local prototype).')
