# 06 — Tests et preuves

[FAIT] Les commandes sont exécutées sur proposed/devops_portal, avec SQLite en mémoire, un SECRET_KEY de test, des chemins temporaires, des clients backend simulés. Aucune migration n'est appliquée à runtime/portal.sqlite3. Les migrations affichées par Django concernent uniquement la base en mémoire.

La suite historique de 170 tests est conservée. Un seul test existant adapte sa fixture ACTION_PROPOSAL au contrat v1 : test_26_proposals_retain_their_own_action. Son assertion d'isolation de proposition est inchangée. Les autres tests restent inchangés. Nouveaux tests : delivery/test_evidence_contracts.py. Voir le nombre exact et le statut dans le journal ci-dessous.

```text
Ran 210 tests in 197.948s
OK (skipped=1)
```

Vérifications :

| Commande / journal | Code retour |
| --- | --- |
| tests.log | 0 |
| migration-check.log | 0 |
| django-check.log | 0 |


## Cas couverts

Bon contexte ; autre commit/repository/pipeline/job/attempt ; utilisateur B ; hash incorrect ; schéma inconnu consultable ; JSON invalide et taille ; timezone et dates ; historique futur ; comptes historiques et identifiants inventés ; trois reruns distincts comparables ; mélange de commits/conditions ; couverture d'un autre commit et chemins relatifs ; dépendances non résolues ; états absents/cycle ; legacy consultable et origine conservée ; import idempotent et événement unique ; rapport plus récent invalide sans retour silencieux à l'ancien ; aucune commande sur REAL (tests historiques) ; autorisation séparée et aucune soumission implicite ; métadonnées non transmises au backend ; aucun contenu secret recopié dans les motifs.

Les tests utilisent unittest / Django TestCase. Les fixtures nouvelles sont explicitement synthétiques ; elles ne constituent ni données d'apprentissage ni mesures du monde réel. Aucun paquet installé.

## Mesures de protection

before.json et after.json recensent les sources protégées et la base SQLite ; verification.json compare les empreintes. Ces contrôles n'affirment pas que tous les fichiers du disque ont été audités. Ils couvrent les composants concernés, dont le runner, l'authentification, les moteurs et 8005. Aucun secret de session n'est exporté.

## Limites de test

Pas de test réseau réel 8005/Ollama/Jenkins ; aucun score ML réévalué ; aucun test de charge concurrente sur SQLite ; une seule machine Windows ; symlink selon privilèges OS. L'admissibilité des déclarations importées n'est pas une attestation externe. La sérialisation canonique et le SHA ne détectent pas un administrateur qui réécrit contenu ET hash.
