# 08 — Décision et reproduction

[FAIT] Proposition isolée ; rien appliqué. Consulter 06-tests-preuves.md et verification.json pour les résultats exécutés, sans confondre un premier essai échoué et la dernière validation.

[INTERPRÉTATION] Valider uniquement ce diff si le blocage explicite des anciennes preuves insuffisantes est acceptable. Aucun effacement, aucune requalification ni migration. Les contrats aident le futur superviseur mais aucun agent n'est créé.

## Reproduction depuis la racine du projet, PowerShell

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\evidence-consolidation-review\verify.py
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\evidence-consolidation-review\review_compatibility.py
```

Le premier exécute la suite historique et nouvelle sur copie, check Django et makemigrations --check --dry-run, génère le diff et contrôle les hashes. Le second relit uniquement les tables métier en mode lecture seule et régénère l'étude d'impact ; un changement concurrent de la base sera signalé par les hashes.

Pour reproduire seulement les nouveaux tests :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\evidence-consolidation-review\verify.py --targeted
```

## Décision attendue

Validation du diff complet et de son impact de compatibilité AVANT application. Ni l'application, ni une migration, ni le redémarrage de services ne sont réalisés par les scripts de revue. La phase Supervisor Agent reste hors périmètre.

## Ce qui restera à vérifier

- Authenticité des futurs imports externes et liens commit/rapports indépendamment attestés.
- Expiration adaptée à chaque source réelle ; aucune durée universelle inventée ici.
- Interface utilisateur facilitant la saisie des métadonnées v1 et les re-collectes ; hors diff minimal.
- Collecteurs de tests et couverture et connexion sécurisée 3.06 ; absents, non simulés comme fonctionnels.
- Atomicité/idempotence concurrente complète des collecteurs ; les contraintes SQL existent mais la gestion de conflit concurrent est une amélioration distincte.
- Disponibilité des moteurs : toujours inconnue sans appel autorisé au backend.
- Validations métier internes de policies/resources/components : restent dans leurs moteurs, aucun remplacement.
