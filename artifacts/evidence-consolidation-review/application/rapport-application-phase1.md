# Rapport d'application — Phase 1 Evidence & Artifact

Date : 19 octobre 2026, contexte utilisateur Africa/Tunis.

## Résultat

[FAIT] Seul le diff explicitement approuvé a été appliqué. Trois fichiers existants modifiés, trois ajoutés. Les hashes des sources actuelles correspondent exactement aux sources proposées et au manifeste approuvé. Le diff a été régénéré en mémoire avant application et comparé octet pour octet au diff approuvé.

[FAIT] La phase 2 n'a pas commencé. Aucun changement de moteur, d'authentification, de runner, du serveur 8005, aucun entraînement, aucune installation ni migration applicative.

## Sauvegarde et périmètre

Sauvegarde SQLite par API backup, avant modification : `portal-before-phase1.sqlite3`, conservée localement dans ce dossier. Ne pas transmettre cette base : elle peut contenir les sessions et données d'authentification.

SHA256 sauvegarde : `220899b89297db728bebb47f4ee5ae6a896b42b84179493dd753fcd49d20f573`.

Intégrité sauvegarde : `ok`. Contrôle des clés étrangères : aucune erreur. Les trois sources existantes ont aussi été copiées sous `rollback/` avant modification.

Diff approuvé SHA256 : `05211f4e22de68348f4bac9d7a98e0bf3fe8a3976ecc6c5772696cb1e80c84e4`.

| Fichier | Opération | SHA256 appliqué |
|---|---|---|
| devops_portal/delivery/evidence_contracts.py | Ajout | `99d53a85dc919fd9cdaef23d4494593e37fd7eaec6f9f10cf98b321c956bb169` |
| devops_portal/delivery/services/dispatch.py | Modification | `a299fcc5bc8f105fce08e969b07ffa03f5ca0e2b2fd8f5a45f96def20c37dc11` |
| devops_portal/delivery/services/evidence.py | Modification | `0f9b18ef5e7a28637434e9e4d58c2be27842e480a72d8a48ab01d80cf20d11fc` |
| devops_portal/delivery/services/provenance.py | Ajout | `963c3a180ef46a8f0e2bac7a3100a96e1b3ddac4b0a45575770e0d339de237cc` |
| devops_portal/delivery/test_evidence_contracts.py | Ajout | `c19860b712b805daad353cea7edb3b97dddce3bbb7b8149e4d618c5e4a22d78b` |
| devops_portal/delivery/tests.py | Modification | `5686c523176d7d117fb5b6c46e5b7c3950849ffb307f31df936c7bbc4b89f21c` |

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
| 1db7b767-ec60-4015-b030-71075905a790 | 4.04 | LEGACY_UNDOCUMENTED |
| 4e99cad6-af46-421b-a59d-341c0c7fc479 | 2.02 | LEGACY_UNDOCUMENTED |
| 5ec656a3-f486-45aa-aae2-4c421d86266e | 4.04 | LEGACY_UNDOCUMENTED |
| 71009aa5-6d48-4cbf-9cad-9b9eaf2cfcd0 | 4.04 | LEGACY_UNDOCUMENTED |
| 8123ad25-6a7f-4a61-8885-ccc3c7b326ef | 2.02 | LEGACY_UNDOCUMENTED |
| 85596f50-26a6-4719-b395-144130db8117 | 4.03 | LEGACY_UNDOCUMENTED |
| a2489613-f983-4fe4-a8bb-f2f6b12c2089 | 4.04 | LEGACY_UNDOCUMENTED |
| a40e1232-67f8-42ef-bf85-8e56532732cf | 4.04 | LEGACY_UNDOCUMENTED |
| b4eea7fc-384f-4570-9b82-b3ae8a36f787 | 4.03 | LEGACY_UNDOCUMENTED |
| d61d3993-58ef-4bb9-9a9d-2f4051490cf1 | 4.04 | LEGACY_UNDOCUMENTED |

Toutes passent de READY à WAITING_DATA. L'interface traduit ce statut par « Preuves à compléter ». Aucun résultat historique n'est supprimé.

Répartition finale :

| Statut | Nombre |
|---|---:|
| FAILED | 3 |
| QUEUED | 1 |
| READY | 6 |
| SUCCEEDED | 4 |
| WAITING_DATA | 81 |

## Tests réellement exécutés

Sources : `devops_portal/` réel, et non `proposed/`. Base des tests : SQLite en mémoire. Les migrations mentionnées dans le journal de tests sont uniquement celles de la base de test éphémère.

```text
Ran 210 tests in 268.37s
OK (skipped=1)
```

[FAIT] 209 réussis, un ignoré pour création de symlink Windows. Nombre identique à la proposition validée : 170 historiques et40 nouveaux. Authentification, isolation A/B, contexte backend, runner/Git, permissions, schémas, origine, temporalité, hash et compatibilité sont couverts par cette suite. Les interactions backend des tests sont explicitement simulées.

`makemigrations --check --dry-run` : `No changes detected`.

`check` : aucun problème détecté.

SQLite applicatif après revalidation : `integrity_check = ok` ; `foreign_key_check` sans erreur.

## Commandes de reproduction

Depuis la racine du projet, PowerShell :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console delivery --settings=workflow.test_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations --check --dry-run
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py check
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
