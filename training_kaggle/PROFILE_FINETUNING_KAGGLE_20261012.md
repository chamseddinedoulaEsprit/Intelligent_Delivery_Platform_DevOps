# Campagne de fine-tuning par profil — 12 octobre 2026

## Résultat de cette préparation

[FAIT] Le catalogue contient 31 profils, dont 16 sélectionnés et 15 de secours.
La nouvelle préparation les couvre tous avec un adaptateur distinct envisagé
par profil sur `Qwen/Qwen3-4B-Instruct-2507`, révision
`cdbee75f17c01a7cc42f958dc650907174af0554`.
Les configurations et leurs empreintes sont dans
`profile-campaign-v1-20261012/campaign.json` et `SHA256.json`.

[FAIT] La commande `kaggle kernels status
chamsdl/idp-qwen3-multitask-tool-review` a répondu COMPLETE. Cela établit
l'accès à cette ancienne campagne, pas la disponibilité actuelle d'un T4,
le quota restant, ni la réussite d'un nouveau fine-tuning.

[FAIT] Les corpus suivants ont été inspectés via leurs manifests et leurs
comptages de partitions, sans consultation des références des jeux scellés :

| Corpus historique | Train / validation / test | Portée |
|---|---|---|
| tool-distillation-v1 | 384 / 64 / 64 | 16 profils, variantes de fixtures synthétiques ; modèles de scénario partagés |
| rcaeval-re2ss-v1 | 120 / 30 / 30 | Deux tâches : fault_localization et root_cause_candidate ; pannes injectées, un système |
| localization-reviewed-v1 | 0 / 0 / pas de test exporté | Aucune ligne admise |
| localization-reviewed-v2 | 0 / 0 / pas de test exporté | Aucune ligne admise ; 74 train et 18 validation en attente |

[FAIT] Le corpus synthétique a été présenté au nouveau contrôleur pour 1.01 :
il a été refusé avant création du notebook. Aucun entraînement ou nouveau
kernel n'a été lancé par ce travail. L'inventaire n'est pas une preuve
d'absence de toute donnée utilisable dans chaque fichier du dépôt.

[INTERPRÉTATION] Relancer les anciens corpus ne constituerait pas une nouvelle
amélioration étayée des 31 profils. RCAEval entraîne deux tâches dont les
décisions sont des services ; le contrat runtime utilise d'autres décisions.
Les adapter par simple changement de l'identifiant serait incorrect. La voie
Qwen de localisation de fichiers reste distincte du profil runtime 2.03.

## Fonctionnement préparé

1. Préparer pour chaque profil trois partitions explicites, distinctes par
   dépôt et famille, chronologiquement admissibles, avec provenance, révision,
   SHA256 de la source et revue réelle des annotations/licences/confidentialité.
   Un benchmark à labels officiels doit garder sa propre provenance et son
   contrat : le nouveau packager ne transforme pas ces labels en revue humaine.
2. Vérifier le contrat du profil, les preuves citées, l'interdiction
   d'exécution et les champs de référence absents de l'entrée. La présence
   indirecte d'un label dans du texte libre exige un audit supplémentaire.
3. Générer un notebook privé autonome contenant uniquement le corpus du profil,
   le trainer et les dépendances ; aucun jeton ou fichier d'authentification.
4. Sur un T4, installer les dépendances, vérifier les SHA256 des partitions,
   la révision chargée, les longueurs réelles et l'absence de troncature.
5. Exécuter deux étapes techniques : gradients présents, finis et non nuls,
   paramètres LoRA modifiés, base gelée, mémoire maximale mesurée, adaptateur
   sauvegardé puis rechargé avec perte finie.
6. Seulement en cas de succès, lancer le fine-tuning dans un nouveau processus
   depuis la base initiale. Les modifications du smoke ne sont pas réutilisées.
7. Générer une comparaison appariée base/adaptateur sur le même test, sans envoyer
   les réponses de référence au modèle. Journaliser les tokens, identifiants de
   tokens, arrêt EOS/limite, sorties brutes, rejets et abstentions du modèle.
8. Conserver les adaptateurs, versions de packages, pertes, comparaisons et
   empreintes. Ne créer aucune archive ZIP dupliquant les grands artefacts.

[FAIT] Les scripts préparent ces opérations. Les chargements CUDA, les gradients,
le rechargement d'adaptateur et les générations n'ont pas été exécutés localement
ou sur Kaggle dans cette nouvelle campagne : ils restent [INCONNU].

## Paramètres initiaux, non optimisés sur un test

Base exacte Qwen 4B ; NF4 avec double quantification ; calcul float16 ;
rang 8, alpha 16 ; dropout 0,05 ; q/k/v/o projections ; seed 42 ;
taux d'apprentissage 0,0001 ; deux époques ; batch 1, accumulation 16.
Limite de conversation 2048 tokens, génération gloutonne sans sampling,
512 nouveaux tokens au maximum. Le précontrôle exige également
prompt + budget de génération ≤ 2048. Aucun exemple trop long n'est tronqué.

[INTERPRÉTATION] Ce sont des paramètres de départ et une recette technique,
pas des hyperparamètres démontrés optimaux pour chacun des profils.
Le temps total des 31 campagnes, le quota et la mémoire nécessaire restent
[INCONNU] avant essais techniques sur les corpus définitifs.

## Sources par famille de profil

Les sources proposées pour chaque identifiant sont dans son `config.json`.
Les recommandations ne sont pas des admissions de données :

- CI/tests/durées : [LRTS](https://github.com/lrtsuser/LRTS),
  [CI-Datasets](https://github.com/elbaum/CI-Datasets).
- Tests instables : [IDoFT/iDFlakies](https://sites.google.com/view/flakytestdataset/).
- Bugs reproductibles : [Defects4J](https://defects4j.org/) et
  [BugsInPy](https://github.com/soarsmu/BugsInPy).
- Microservices : [RCAEval](https://arxiv.org/abs/2412.17015),
  en conservant sa portée service/télémétrie et ses labels de panne injectée.
- Défauts au commit : [ApacheJIT](https://github.com/hosseinkshvrz/apachejit),
  qui ne devient pas un label de module sans transformation justifiée.
- Dépendances : [OSV](https://google.github.io/osv.dev/api/) et
  [NVD](https://nvd.nist.gov/vuln/data-feeds), joints aux versions et scanners.
- IaC : [IaCSecBench](https://github.com/mchittineni/iacsecbench), à auditer.
- Anomalies : [NAB](https://github.com/numenta/NAB), benchmark général,
  pas une preuve de transfert aux incidents de votre plateforme.
- Recherche d'incidents : [postmortems.app](https://postmortems.app/about),
  corpus rétrospectif, avec conditions de réutilisation à examiner.

Les risques d'action, approbations, retours arrière, SLA, propriétaires et
politiques exigent vos données opérationnelles. Aucun score métier local
ni résultat de remédiation n'est fabriqué pour compléter les profils.

## Commandes reproductibles

Depuis la racine, pour un corpus réellement prêt (les arguments DATA et OUT
sont des chemins à fournir, pas des données déjà présentes) :

```powershell
python -m unittest training_kaggle.test_profile_campaign training_kaggle.test_training_contracts -v
python -m training_kaggle.profile_campaign package --profile 1.04 --data DATA --out OUT --owner chamsdl
python -m training_kaggle.profile_campaign submit --package OUT
```

`package` valide avant de créer le dossier. `submit` est une action explicite,
vérifie l'empreinte du notebook, demande un T4 et enregistre la tentative avant
le contact réseau. Une tentative enregistrée interdit une resoumission aveugle.
Le succès de `push` n'est jamais présenté comme la fin de l'entraînement.

## Portée de l'évaluation et intégration ultérieure

La comparaison compte séparément schéma, acceptation, rejets, abstentions,
décision exacte et références exactes, plus les cas discordants. Une référence
existante ne prouve pas la pertinence de l'explication. Ces comptes ne suffisent
pas à promouvoir automatiquement un adaptateur ni à annoncer une expertise.

Les prédictions numériques, scanners, calculs de graphe, politiques et simulations
restent dans les outils spécialisés. Le fine-tuning du LLM concerne ses réponses
en français fondées sur les preuves. L'installation ultérieure dans Ollama
nécessitera fusion/conversion séparée, empreintes et nouvelle validation locale.
L'application, ses modèles runtime, la route, le garde-fou et les protocoles
historiques n'ont pas été modifiés par cette préparation.

Statut : prototype. Prochaine étape : constituer et admettre un premier corpus
compatible par profil avant soumission, en commençant par les sources disponibles
et les tâches dont la cible est réellement documentée.
