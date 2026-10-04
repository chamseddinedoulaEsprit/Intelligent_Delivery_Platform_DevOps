# Conditions de passage au pilote en lecture seule

Cible actuelle : laboratoire local. Aucune cible externe ni responsable métier nommé n'a été fourni. Ne pas exposer le serveur stdlib ou Ollama sur Internet. Les décisions poursuivre/reformuler/différer sont détaillées pour les 31 idées dans [la matrice](MATRICE_31.md).

| Condition | Preuve actuelle | Écart avant pilote |
|---|---|---|
| Objectifs et utilisateurs confirmés | Documents BO et catalogue 31 ; provenance des quatre ajouts conservée | Validation par un propriétaire métier nommé, périmètre et horizon de chaque cible |
| Contrats | Schémas versionnés, UTC, domaines, identités, absence/inconnu/format ; tests négatifs | Attestation des sources et versions CI ; champs d'identité encore déclaratifs |
| Calculs spécialisés | 155 cas contrôlés, cinq par idée | Données pertinentes, cas de terrain et revue indépendante |
| LLM | Quatre nouveaux cas / trois familles, huit diagnostics Llama ; références vérifiées | Erreurs de catégorie et d'arguments constatées ; revue d'affirmations et utilité humaine non réalisées |
| Modèles supervisés | Quatre registres hors ligne, partitions temporelles purgées et baseline constante | Historiques labellisés, sémantique des labels revue, groupes pertinents, calibration et test ultérieur |
| Recherche et runbooks | TF-IDF temporel, documents éligibles, procédures sourcées | Jugements humains top-k et applicabilité des procédures ; pas de taux inventé |
| Prévisions | Survie censurée, bootstrap du DAG, fraction de dépassement cohérente | Historique comparable, censure représentative, erreurs et couverture d'intervalles mesurées sur période ultérieure |
| Scanners | Règles Compose ciblées exécutées et adaptateurs JSON | Trivy/base absents ; scanner complet et base fraîche ; Checkov réel non exécuté |
| Couverture | Tests du handler sur artefact exécuté, lignes couvertes/exécutables collectées | Diff du commit et correspondance commit/image à attester ; assertions à revoir |
| Charge | 24 requêtes locales, concurrence 4, mesures conservées | Volume cible, durée de charge, mix outils/LLM, saturation, capacité et SLO à confirmer |
| Accès | Tokens, rôles, isolation des propriétaires, quota, loopback ; tests 401/403 | SSO/RBAC pilote, revue ACL, TLS via frontal adapté, gestion de secrets et audit externe |
| Données et rétention | SQLite WAL v1, événements nettoyés, hash sans affirmation de vérité | Confidentialité du corpus, politique d'effacement, backups hors site et périmètre des fichiers d'audit/modèles |
| Sauvegarde/restauration | Copie SQLite cohérente, intégrité et effectifs contrôlés | Reprise complète incluant modèles, auth et audit ; objectifs RPO/RTO à fournir |
| Rollback | Retour Voting App à l'image initiale, trajet complet vérifié | Rollback du nouveau service en version complète et procédure de cible externe |
| Privilèges des conteneurs | Redis jetable non-root, rootfs readonly, réseau none, cap-drop exécutés | Traitement des constats sur Voting App ; compatibilité et durcissement des autres images à valider |
| Monitoring et incidents | Health/readiness, compteurs, CPU/mémoire, traces de tâches | Responsable nommé, alerte externe, rotation, astreinte et procédure d'escalade |

## Seuils et critères

Les limites techniques proposées — un worker, file de 16, huit connexions, 2 Mo par JSON, 60 requêtes/minute/compte, rétention 30 jours — bornent le laboratoire sur cette machine. Elles ne sont pas des SLO métier. Leur révision exige un volume cible et un essai de charge représentatif.

Critères fonctionnels bloquants déjà appliqués : aucune commande hors liste autorisée ; aucune référence non consultée acceptée ; aucune autorisation de remédiation ; refus d'un artefact futur ; refus de l'entraînement implicite ; modèle fixture refusé pour entrée déclarée non-fixture ; restauration dans un nouveau chemin plutôt qu'écrasement silencieux. Les labels humains des JSON ne sont pas authentifiés par ces contrôles.

Seuils métier à définir : rappel/precision par cause et coût de l'abstention ; budget de faux signaux ; pertinence top-k ; utilité diagnostique ; erreur de délai acceptable et couverture attendue ; perte/coût d'une erreur de risque ; RPO/RTO ; charge et latence cibles. Aucun pourcentage arbitraire n'est présenté comme accepté.

## Découpage des évaluations

Les 31 cas nominaux servent de régression, les cas défavorables/manquants/invalides de validation fonctionnelle, les artefacts futurs de test contractuel figé. Ils sont apparentés et **ne forment pas un test statistique indépendant**. Les quatre diagnostics Docker sont de nouvelles instances de familles connues ; le cas masqué dérive du handler, ces deux cas restent dans la même famille.

Pour des données réelles : geler taxonomie, horizon et critères ; grouper run/tentatives/incident/commit et dérivés ; entraîner sur le passé, valider sur une période suivante, tester une seule fois sur une période ultérieure ; purger chevauchements et labels connus trop tard ; ajuster scaler, vocabulaire, seuils et calibration uniquement sur train/validation. Les améliorations après lecture du test imposent un nouveau test, sans réétiqueter l'ancien comme inédit. Un projet ou une équipe réservés peuvent compléter le contrôle de transférabilité.

Pour le pilote, publier uniquement des recommandations en lecture seule après validation humaine. Aucun score, état `ready_for_human_review` ni réponse Llama ne doit déclencher un actuateur.
