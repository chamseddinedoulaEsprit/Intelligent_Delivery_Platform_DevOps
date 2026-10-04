# Bilan vérifiable — laboratoire local durci

Date de lecture : 4 octobre 2026, Africa/Tunis. Le dossier conserve le nom de campagne `hardened-20261003` commencé la veille. Les traces sont horodatées en UTC.

**Niveau atteint : laboratoire local durci, pas production.** Interface authentifiée sur http://localhost:8003 ; le service historique 8002 reste une démonstration distincte.

## Réalisé et exécuté

- 81 tests logiciels réussis (qualification-release/tests.json). Ils comprennent les contrôles d’accès, contrats, stockage, modèle hors ligne et refus LLM simulés.
- 155/155 cas fonctionnels des 31 idées, références figées avant exécution. Fixtures apparentées : aucune validation statistique indépendante.
- Quatre modèles logistiques entraînés hors ligne avec partitions chronologiques 60/20/20 purgées ; inférence via versions enregistrées. Données fictives explicites, aucune promotion en production.
- Parcours Vote → Redis → worker → PostgreSQL → Results exécuté ; logs, états, configuration, durées et deux contrats du handler avec couverture de lignes collectés.
- Premier redémarrage Redis isolé échoué et conservé ; essai corrigé réussi, conteneur supprimé après contrôle de propriété. Aucun équivalent implicite à une restauration Voting App.
- Rollback applicatif : passed. Panne observée sur image trial, image initiale restaurée et trajet de vote complet vérifié.
- API : 31 exemples terminés, calculs séparés de Llama ; sans modèle supervisé enregistré pour la requête, réponse needs_data.
- Charge locale : 24 requêtes, concurrence 4, toutes HTTP 200 ; moyenne 0.0104 s, maximum 0.0514 s. Test de fumée, aucun engagement de capacité/SLA.
- Sauvegarde SQLite et restauration dans un nouveau chemin : intégrité et effectifs identiques. Schéma stockage v1, tâches interrompues conservées sans relance implicite.

## Comparaison réelle des diagnostics

Quatre cas, trois familles déjà connues, une répétition. Les données du contrôleur sont exclues des vues consultables. Huit diagnostics Llama réels ; aucune conclusion de supériorité statistique.

| Politique | Correct + protocole valide | Protocole valide | Durée moyenne |
|---|---:|---:|---:|
| baseline | 3/4 | 4/4 | 0.14 s |
| agent | 3/4 | 4/4 | 0.14 s |
| adaptive | 3/4 | 3/4 | 38.11 s |
| fixed | 2/4 | 4/4 | 25.24 s |

Les protocoles baseline/agent ne sont pas des sorties LLM. Les métriques par classe, abstentions et effectifs sont dans `classification-metrics.json`. Aucun jugement humain de pertinence top-k, d’utilité ou de véracité des explications n’a été inventé.

Échecs conservés : Redis mal classé par baseline, agent et collecte fixe ; argument evidence_ids interdit envoyé par Llama adaptatif ; diagnostic dependency sans preuve sur le cas masqué par la collecte fixe. Le schéma et la référence valides ne suffisent donc pas à un diagnostic correct.

Explication A via API : première réponse 2.03 invalide car la décision avait été traduite en français (api-llama.json). Le schéma v2 contraint les libellés machine avant génération ; le nouvel appel réel est validated (api-llama-v2.json), sans remplacement de réponse. Son résumé reste générique et son utilité humaine n’est pas validée. Ces deux appels sont distincts des huit diagnostics B ci-dessus.

## Blocages et limites concrets

- Trivy et sa base absents : aucun scan de vulnérabilités réel. Adaptateurs Trivy/Checkov disponibles, imports non attestés ; scanner Compose limité exécuté sur la configuration réelle.
- Pas d’historique métier labellisé et revu : aucun des quatre modèles supervisés ne peut être qualifié pour production. Prévisions, recherche et préférences demandent leurs données pertinentes et une évaluation humaine.
- Couverture collectée sur le handler avec queue double ; lignes modifiées du commit et attestation commit/image manquantes. L’outil 3.06 retourne needs_data sur ce dossier réel.
- Reproduction 1.09 : mutation contrôlée de l’adaptateur, pas recherche causale dans de véritables commits.
- Voting App conserve ses privilèges et son secret de démonstration historiques ; les constats du scanner sont ouverts. Seul le Redis jetable de l’essai utilise utilisateur non privilégié, réseau isolé, rootfs en lecture seule et capabilities supprimées.
- Identités, autorisations et preuves métier des JSON restent déclaratives. Pas de SSO, validation de signataire, collecte CI automatisée, hébergement externe ou actuateur de production.
- API WSL en boucle locale : tokens dans fichier local, un worker, file bornée et quotas. Le stockage sur /mnt/c dépend aussi des ACL Windows/OneDrive ; un pilote doit déplacer secrets et données vers un espace Linux contrôlé et confirmer la politique de sauvegarde.
- Responsable d’exploitation, rétention métier, SLO, seuils d’alerte et critères d’acceptation à confirmer. Les valeurs techniques 16 tâches/8 connexions/60 requêtes par minute/30 jours sont des limites de laboratoire.

## Livrables et références

- [Matrice complète CSV](MATRICE_31.csv) et [Markdown](MATRICE_31.md).
- [Déploiement, sauvegarde, restauration et rollback](EXPLOITATION.md).
- [Architecture et maturité](ARCHITECTURE.md).
- [Conditions du pilote](PRODUCTION_CHECKLIST.md).
- Traces : final-31/, qualification/, runtime-collection/, isolated-restart-retest.json, real-inputs/, llm-comparison-v2/, application-rollback/, api-load.json.
- Les anciens rapports et campagnes restent distincts ; source_only ne compte jamais comme restauration Docker.

Les avantages métier restent hypothétiques. Les travaux indépendants ont été poursuivis malgré les capacités bloquées. Le pilote externe nécessite encore les validations listées ; aucune publication ou modification de réglage global effectuée.

## Vérifications finales

Le [rapport de preuves](../../lab/results/hardened-20261003/REPORT.md) contient aussi les vérifications finales : accès authentifié depuis Windows, repli explicite durant l'indisponibilité d'Ollama puis readiness disponible, nouveau trajet complet sur images figées et restauration de la base réelle du service avec 64 événements contrôlés. Le lancement au premier plan dans Ubuntu est la procédure qualifiée ; conserver le terminal ouvert pendant la présentation.
