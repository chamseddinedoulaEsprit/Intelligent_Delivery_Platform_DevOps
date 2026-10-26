# Remplacements et campagne QLoRA — 12 octobre 2026

[FAIT] Le catalogue, l'inventaire et la matrice sélectionnent maintenant les
quatre remplaçants. Les quatre anciennes idées restent dans le catalogue comme
backups ; la matrice antérieure est conservée. Le portefeuille actif reste de
16 idées. Aucun adaptateur nouvellement entraîné n'est installé dans l'application.

| Ancienne sélection | Nouvelle sélection | Rôle du calcul spécialisé |
|---|---|---|
| 1.03 — MTTR | 1.07 — Incidents similaires | Recherche lexicale ; le LLM explique les résultats |
| 3.01 — Risque de déploiement | 3.05 — Configurations IaC | Règles statiques bornées ; le LLM explique les constats |
| 3.02 — Prédiction de défauts | 3.06 — Lacunes de couverture | Diff et couverture exécutée à la même révision |
| 4.01 — Délais | 4.09 — Chemin critique | Plus long chemin d'un DAG avec durées observées |

## Exécution réellement soumise

[FAIT] La commande de soumission du profil 1.07 a réussi le 12 octobre à
10:14 UTC. Kaggle a créé le slug `chamsdl/idp-profile-1-07-qlora`, différent du
slug demandé dans les métadonnées. Le contrôle de ce slug a retourné `QUEUED`.
Cela ne prouve ni le démarrage des étapes GPU, ni leur réussite.

Kernel privé : https://www.kaggle.com/code/chamsdl/idp-profile-1-07-qlora

Paquet exécuté : `submission-selected-107-public-tool-v3/`.
La commande, la réponse Kaggle et l'empreinte du notebook sont conservées dans
`SUBMISSION.json` et `PREPARATION.json`. Les préparations antérieures restent
conservées ; elles n'ont pas été soumises par cette campagne.

## Corpus 1.07 et portée

[FAIT] Source : index public `icco/postmortems`, révision
`8d8ae84553f3b2f02bc3c6aed6e4f78c3faa2c15`, licence GPL-3.0 déclarée par
le dépôt. Les licences et les octets acquis sont conservés et empreintés dans
`datasets/selected-public-sources-v1-20261012/`. Les résumés enrichis du dépôt
ne servent pas de vérité causale : seuls titre, URL et entreprise sont utilisés.
Les articles liés ne sont pas copiés.

[FAIT] 242 documents acquis ; 196 ont les métadonnées nécessaires ; les 46
exclusions et leurs motifs sont listés dans le manifeste. Le corpus v2 contient
170 conversations train, 40 validation, 27 test, réparties par 91 chaînes de
noms d'entreprise. Les réponses expliquent les décisions réellement produites
par l'outil TF-IDF ; elles sont explicitement synthétiques, sans approbation
humaine. Elles ne constituent pas des jugements de pertinence annotés.

[INTERPRÉTATION] Cet essai peut apprendre la restitution française d'un résultat
calculé. Les requêtes dérivées des titres sont faciles ; il ne peut établir une
capacité de recherche sur des incidents réels. Les alias d'entreprise et les
gabarits partagés limitent l'indépendance des partitions. La licence GPL doit
rester visible lors de toute redistribution ; cet essai n'est pas une validation
juridique de commercialisation.

[FAIT] Le premier corpus a été refusé pour duplication de prompts. Il est
conservé. Un premier rapport de tokens comptait les clés d'un BatchEncoding au
lieu des tokens ; il est conservé comme invalide. Le comptage corrigé vérifie les
237 conversations : maximum 1 072 tokens de prompt, budget de sortie 512,
limite 2 048, aucune troncature. Voir
`datasets/selected-107-public-tool-v2-20261012/token-preflight-corrected.json`.

## Paramètres et contrôles

[FAIT] Notebook préparé pour T4 : Qwen/Qwen3-4B-Instruct-2507 à la révision
`cdbee75f17c01a7cc42f958dc650907174af0554`, NF4 double quantification,
float16, LoRA rang 8/alpha 16, taux 1e-4, deux époques, graine 42.
Les deux étapes de smoke test doivent réussir avant le lancement du train
complet. Le notebook contrôle gradients finis/non nuls, variation des poids
LoRA, gel de la base, mémoire, sauvegarde et rechargement de l'adaptateur.
Il compare ensuite base et adaptateur sur le même test, sans réparation de JSON
et sans promotion automatique. Les sorties brutes et motifs d'arrêt sont enregistrés.

[FAIT] Les 25 tests locaux passent : contrats des agents, admission, fuites entre
partitions, corpus revus, mode explicite de supervision par outil, empreintes,
références inconnues et compilation des notebooks générés.
Commande : `python -m unittest delivery_agents.test_agents training_kaggle.test_profile_campaign training_kaggle.test_reviewed_corpus training_kaggle.test_tool_distillation -q`.
[INCONNU] Les performances, la mémoire GPU réelle et la réussite de ce nouveau
notebook ne sont pas encore mesurées.

## Préparation des trois autres remplacements

Les configurations reproductibles sont dans
`selected-profile-campaign-v3-20261012/`. Elles attendent des corpus admissibles.

| Profil | Données disponibles ici | Données encore nécessaires avant soumission |
|---|---|---|
| 3.05 | README, licence Apache-2.0 et un fixture Terraform Checkov empreintés | Plus de projets, parsing HCL vérifié, règles exécutées et labels issus du scanner. Neutraliser les noms de fixture pass/fail ; expressions non résolues classées inconnues. Cas conformes, violations et abstentions. |
| 3.06 | Contrat et calcul spécialisé ; aucune nouvelle mesure de couverture | Sources versionnées, diff et lignes exécutables/couvertes de la même révision, tests réellement exécutés. Ne pas consommer les cohortes Defects4J scellées pour l'entraînement. |
| 4.09 | Contrat de calcul DAG ; aucune nouvelle donnée DAG/durée admissible | DAG réels et durées de jobs réellement mesurées. Des CSV de durées CI seuls ne donnent pas les dépendances. Cas cycliques/manquants pour l'abstention. |

[FAIT] L'acquisition CI-Datasets n'a récupéré que sa documentation, pas les
archives de mesures. LRTS a été interrompu à la limite de taille de fichier ;
le motif est conservé. Aucune de ces acquisitions n'est déclarée corpus SFT.

[INTERPRÉTATION] Pour ces tâches, entraîner le LLM sur des décisions vérifiées
des outils est plus défendable que lui faire inventer les calculs. Les jeux
doivent être séparés par projet et par famille, comporter des preuves exactes
et inclure les données insuffisantes. Les fixtures et cibles automatiques
restent de la supervision par outil, pas une revue experte.

## Suite concrète

1. Récupérer les résultats du kernel 1.07 dans un nouveau dossier, vérifier les
   empreintes et les étapes smoke/train, puis comparer à la base sur le test gelé.
2. Compléter les artefacts manquants des trois profils, produire les cibles avec
   leurs outils, vérifier provenance/licences/confidentialité et les partitions.
3. Effectuer le précontrôle de tokens et soumettre un notebook privé par profil
   seulement avec un corpus vérifié. Un échec smoke interdit le train complet.
4. Ne retenir un adaptateur qu'après évaluation ; conversion Ollama et activation
   restent une étape distincte. Statut actuel des profils : prototype.

Sources publiques consultées :
https://github.com/icco/postmortems ; https://postmortems.app/about ;
https://github.com/bridgecrewio/checkov ; https://github.com/elbaum/CI-Datasets ;
https://github.com/lrtsuser/LRTS.
