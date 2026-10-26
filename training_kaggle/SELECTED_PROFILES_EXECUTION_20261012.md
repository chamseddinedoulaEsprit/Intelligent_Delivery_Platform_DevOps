# Périmètre actif : les 16 idées sélectionnées

Le travail vise les 16 idées de base. La préparation des 31 profils précédente
reste historique ; la commande `profile_campaign plan` produit désormais
uniquement les 16 sélectionnées. Les profils de secours sont exclus d'une
préparation Kaggle sauf remplacement explicite, motivé, d'une idée du même BO.
Le catalogue et les modèles de l'application conservent leurs identifiants.

## Ordre de travail et critères utiles

| ID | Composant à développer/évaluer | Données nécessaires | Priorité / remplacement éventuel |
|---|---|---|---|
| 1.01 | Classification phase/mécanisme et explication avec abstention | Logs CI annotés ; LRTS/GHALogs à auditer | Premier lot ; mesurer rappel par catégorie et faux diagnostics |
| 1.02 | Prédiction avant le run, modèle tabulaire | Historique CI temporel, pré-run seulement | Deuxième lot ; tester contre fréquence historique |
| 1.03 | Estimation de restauration avec censure | Vrais incidents ouverts/restaurés horodatés | Collecte préalable ; 1.07 recherche d'incidents comme repli si historiques de restauration introuvables |
| 1.04 | Suspicion d'instabilité et contrôles de comparabilité | IDoFT/FlakeFlagger puis exécutions comparables et cas stables | Premier lot ; ne pas apprendre des labels Category/Status présents dans l'entrée |
| 2.01 | Risque, préconditions et inconnues explicites | Politiques internes, preuves des contrôles | Premier lot à règles ; aucune probabilité de succès inventée |
| 2.02 | Dossier de faits/hypothèses, explication courte citée | Observations datées ; RCAEval pour benchmark service distinct | Premier lot LLM ; mesurer les affirmations soutenues |
| 2.03 | Localisation de composants/configurations, classement borné | Traces, composants, contradictions vérifiées | Premier lot runtime ; la campagne Qwen fichiers sans gain ne valide ni n'invalide ce contrat |
| 2.08 | Classement des remédiations admissibles | Candidats, politique, preuves et réversibilité | Premier lot à règles ; ordre consultatif, pas d'exécution |
| 3.01 | Risque d'incident après déploiement, préflight | Vrais déploiements et incidents ultérieurs liés | Collecte préalable ; 3.05 détection IaC comme repli si labels indisponibles |
| 3.02 | Risque de défaut du module modifié | ApacheJIT à adapter : commit ≠ module ; attribution vérifiée | Deuxième lot ; 3.06 couverture des lignes modifiées si attribution non démontrable |
| 3.03 | Scanner daté + blocage par politique | Rapport scanner réel, SBOM, OSV/NVD | Premier lot ; incomplet ne devient pas « propre » |
| 3.04 | Diff exact des configurations versionnées | Snapshots attendu/observé et dérives approuvées | Premier lot déterministe ; aucune nécessité de ML pour le diff |
| 4.01 | Durée restante et hypothèses de scheduling | DAG + durées comparables historiques | Deuxième lot ; 4.09 chemin critique comme repli si pas d'historique de durée exploitable |
| 4.02 | Propagation des blocages sur liens forts | DAG réel et états datés | Premier lot déterministe ; distinguer impact potentiel et observé |
| 4.03 | Déviation statistique, persistance, alertes | Séries CI historiques ; NAB seulement comme benchmark général | Deuxième lot ; mesurer faux positifs et avance réelle |
| 4.04 | Analyse descriptive des cohortes CI | Exécutions, statuts et durées datés | Premier lot ; réconcilier comptes avant résumé LLM |

[INTERPRÉTATION] Les remplacements ci-dessus sont des solutions de repli
concrètes, choisies pour un MVP lorsque la donnée indispensable à la sélection
ne peut pas être constituée. Ils changent la fonctionnalité : 1.07 ne prédit
pas le MTTR, 3.05 ne prédit pas les incidents post-déploiement, 3.06 ne prédit
pas les défauts, 4.09 ne fournit pas une distribution de durées futures.
Ils ne sont pas promus automatiquement sur une absence de mesure.

## Remplacement : règle de travail

Conserver l'idée sélectionnée tant qu'elle peut être livrée dans son périmètre
avec un outil adapté et des preuves. Consigner un remplacement uniquement si :

1. un blocage de données indispensable est établi après inventaire ciblé, ou
   un échec métier apparaît sur une évaluation réservée ;
2. la preuve et le motif sont enregistrés, sans transformer un test manquant
   en échec du modèle ;
3. le secours du même BO a ses propres entrées, contrôles et évaluation ;
4. sa portée réduite est annoncée, les résultats de l'ancienne idée sont gardés.

La CLI `package --profile SECOURS --replacement-for SELECTION
--replacement-reason MOTIF` impose un remplacement explicite du même BO.
Ces arguments ne prouvent pas à eux seuls la qualité de la décision : le dossier
d'évaluation doit la justifier. Aucun remplacement runtime n'est exécuté ici.

## Ce qui a été exécuté

L'audit `audit_selected_profiles.py` exécute les 16 outils spécialisés sur
leurs fixtures déclarées fictives, avec quatre contrôles : décision attendue,
absence d'autorisation d'exécution, entrée non modifiée, refus d'entrée absente.
Ce sont des contrôles logiciels ; aucune génération LLM n'est lancée.
Le rapport et son SHA256 sont conservés dans
`selected-profile-campaign-v2-20261012/technical-audit/`.

[FAIT] L'exécution du 12 octobre donne 16/16 profils passant les quatre contrôles
sur fixtures. Les 14 tests unitaires de campagne et de contrat d'entraînement
passent également. Aucune précision métier n'a été mesurée par ces tests.

Les configurations de campagne sont dans
`selected-profile-campaign-v2-20261012/campaign.json`.
L'essai GPU et la comparaison base/adaptateur restent soumis à l'admission
de données spécifiques à chaque idée. Il n'est pas nécessaire d'entraîner le
LLM pour remplacer un calcul exact, un scanner ou une règle de politique.

Statut : prototypes et composants à évaluer ; aucune expertise revendiquée.
