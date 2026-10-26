# Analyse après gel — localisation Defects4J, 11 octobre 2026

## Intégrité et séquence

[FAIT] Le run HF/Qwen déjà archivé n'a pas été relancé ni modifié. Son fichier d'entrées a pour SHA256 `3dafe581e113476d971bb554236417ce4a9cf6dad0a62cefe1bebb370538235d`; `generations.jsonl` a pour SHA256 `cd32c96f9469388f8de2ea7a344bdbde17eb37490d1db1c1a45a239ca56462f1`. Les 8 fichiers déclarés par le manifeste du run ont été vérifiés par taille et SHA256.

[FAIT] Les références exactes proviennent du dépôt Defects4J à la révision figée `8c16da8230843cdc918eaf4ddb449637f02b83c6`. L'extraction contient les 24 patchs demandés; les 26 artefacts de son manifeste ont été vérifiés par taille et SHA256. Le manifeste confirme qu'aucun patch n'a été attaché au run d'inférence et qu'aucun modèle n'a été chargé lors de l'extraction.

[FAIT] L'audit structurel pré-score a été produit avant la lecture des générations par le scorer. Son SHA256 est `674d4b8db005b9e621597a27290955d014a3a7ffda8e9a8572238dd15c53efd6`. Il indique explicitement `model_outputs_read=false` et `ranking_metrics_computed=false`. Il a trouvé des signaux associés aux cibles : le nom de classe cible apparaît dans la trace de 16/24 cas; la cible est première dans l'ordre de sélection déterministe dans 13/17 cas où elle est présente, et première après mélange dans 3/17; elle est l'unique meilleure correspondance de nom de test dans 13/24 cas. L'extrait cible est l'unique plus long dans 1 cas et l'unique plus court dans 4 cas; le paquet de la cible est partagé par la majorité du pool dans 13 cas. Ces signaux sont conservés comme limites, sans retirer ni réordonner de cas.

| Projet | Cas | Cible présente / absente | Classe cible dans trace | Cible première sélection / après mélange | Nom de test meilleure correspondance unique | Paquet partagé par majorité | Extrait cible seul plus long / plus court |
|---|---:|---:|---:|---:|---:|---:|---:|
| [FAIT] Compress | 8 | 7 / 1 | 7 | 6 / 2 | 4 | 6 | 0 / 1 |
| [FAIT] Jsoup | 8 | 4 / 4 | 3 | 2 / 0 | 3 | 4 | 1 / 0 |
| [FAIT] Time | 8 | 6 / 2 | 6 | 5 / 1 | 6 | 3 | 0 / 3 |

## Évaluabilité et résultats

[FAIT] Sur les 24 cas de la cohorte, 17 satisfont la règle gelée : cible faible présente dans le pool, au moins trois fichiers source distincts et prompt au plus 4096 tokens. Sept cas ont une cible absente; ils restent dans la cohorte et sont « non évaluables pour le classement », pas des échecs du modèle. Le seuil de 12 est atteint.

| Condition / baseline | N évaluables | Top-1 | Top-3 | MRR |
|---|---:|---:|---:|---:|
| [FAIT] Qwen base, consigne B | 17 | 2/17 (11,8 %) | 4/17 (23,5 %) | 0,157 |
| [FAIT] Premier candidat après mélange | 17 | 3/17 (17,6 %) | 15/17 (88,2 %) | 0,461 |
| [FAIT] Ordre de sélection avant mélange | 17 | 13/17 (76,5 %) | 16/17 (94,1 %) | 0,858 |
| [FAIT] BM25 sur le pool commun | 17 | 8/17 (47,1 %) | 16/17 (94,1 %) | 0,672 |
| [FAIT] Aléatoire, moyenne de 10 000 tirages par cas | 17 | 25,0 % | 75,2 % | 0,521 |

[FAIT] BM25 n'a pas servi à construire les pools v2 (`bm25_used=false` dans le manifeste), mais utilise ces mêmes pools; il est donc rapporté comme baseline non indépendante. L'ordre de sélection avant mélange utilise les signaux de nom et de paquet utilisés lors de la construction; il est aussi non indépendant. L'audit montre que cet ordre place la cible première dans 13 des 17 cas évaluables.

[FAIT] Comparaison appariée Top-1, sur les 17 cas : contre le premier candidat mélangé, Qwen gagne sur 2 cas, perd sur 3 et est à égalité sur 12; contre BM25, il gagne sur 2, perd sur 8 et est à égalité sur 7. Contre la probabilité de succès aléatoire moyenne propre à chaque cas, il dépasse cette moyenne sur 2 cas et reste en dessous sur 15; il ne s'agit pas d'un tirage aléatoire unique.

[FAIT] Bootstrap apparié par cas, 10 000 réplications, IC percentile 95 % pour la différence Qwen moins baseline : Top-1 vs premier candidat `[-0,294; 0,176]`; MRR vs premier candidat `[-0,520; -0,074]`; Top-1 vs moyenne aléatoire `[-0,251; 0,044]`; MRR vs moyenne aléatoire `[-0,502; -0,189]`. Le bootstrap par cas ignore la corrélation intra-projet et ses intervalles peuvent être optimistes.

| Projet (descriptif) | N évaluables | Qwen Top-1 / Top-3 / MRR | Premier mélangé Top-1 / Top-3 / MRR | BM25 Top-1 / Top-3 / MRR | Sélection avant mélange Top-1 / Top-3 / MRR |
|---|---:|---:|---:|---:|---:|
| [FAIT] Compress | 7 | 14,3 % / 14,3 % / 0,143 | 28,6 % / 100 % / 0,524 | 28,6 % / 100 % / 0,595 | 85,7 % / 85,7 % / 0,893 |
| [FAIT] Jsoup | 4 | 25 % / 50 % / 0,333 | 0 % / 75 % / 0,354 | 25 % / 75 % / 0,479 | 50 % / 100 % / 0,708 |
| [FAIT] Time | 6 | 0 % / 16,7 % / 0,056 | 16,7 % / 83,3 % / 0,458 | 83,3 % / 100 % / 0,889 | 83,3 % / 100 % / 0,917 |

[FAIT] Les résultats par projet sont descriptifs. Aucun verdict propre à Time n'est formulé.

## Sorties, conformité et cas

[FAIT] Les 24 sorties sont valides JSON et schéma, acceptées par le garde-fou; il n'y a aucun rejet, aucune raison de rejet et aucune autorisation d'exécution. Le modèle s'est abstenu dans 18/24 cas et a proposé des fichiers dans 6/24. Les 24 générations se sont terminées par EOS; aucune n'a atteint la limite de 512 tokens. Les sorties rejetées comptent comme échecs de classement selon la règle gelée; il n'y en a aucune ici. Les abstentions valides restent des échecs de classement lorsque la cible est présente.

[FAIT] Un audit mécanique séparé, sans références ni labels, a contrôlé les 22 identifiants de preuve cités par les six sorties `candidate`: tous existent dans les preuves visibles et chacun est relié à un fichier classé; chaque fichier classé possède au moins un identifiant cité. Cela vérifie le lien ID/fichier, pas le soutien sémantique de l'explication.

| Cas | Évaluable | Sortie | Rang faible de la cible |
|---|---|---|---:|
| [FAIT] Compress-22 | oui | abstention | — |
| [FAIT] Compress-25 | oui | abstention | — |
| [FAIT] Compress-16 | oui | abstention | — |
| [FAIT] Compress-15 | oui | abstention | — |
| [FAIT] Compress-19 | oui | candidate | 1 |
| [FAIT] Compress-13 | non, cible absente | candidate | — |
| [FAIT] Compress-10 | oui | abstention | — |
| [FAIT] Compress-37 | oui | abstention | — |
| [FAIT] Jsoup-91 | non, cible absente | abstention | — |
| [FAIT] Jsoup-85 | oui | candidate | 1 |
| [FAIT] Jsoup-84 | oui | abstention | — |
| [FAIT] Jsoup-53 | non, cible absente | abstention | — |
| [FAIT] Jsoup-43 | oui | abstention | — |
| [FAIT] Jsoup-46 | non, cible absente | candidate | — |
| [FAIT] Jsoup-67 | oui | candidate | 3 |
| [FAIT] Jsoup-17 | non, cible absente | abstention | — |
| [FAIT] Time-22 | non, cible absente | abstention | — |
| [FAIT] Time-23 | oui | abstention | — |
| [FAIT] Time-27 | oui | candidate | 3 |
| [FAIT] Time-15 | oui | abstention | — |
| [FAIT] Time-16 | oui | abstention | — |
| [FAIT] Time-25 | oui | abstention | — |
| [FAIT] Time-19 | oui | abstention | — |
| [FAIT] Time-24 | non, cible absente | abstention | — |

## Application de la règle et limites

[FAIT] Le nombre évaluables dépasse le minimum, mais Qwen ne dépasse pas le premier candidat mélangé ni la moyenne aléatoire sur Top-1 et MRR; aucun des quatre intervalles requis n'est entièrement positif. La décision selon la règle gelée est : **« aucune valeur de classement démontrée »**.

[INTERPRÉTATION] Sur cette tâche et cette cible faible, la consigne B favorise surtout l'abstention et ne montre pas de valeur de classement. Le résultat n'établit pas que les explications ou les abstentions sont sémantiquement bonnes ou mauvaises.

[FAIT] Le chevauchement patch/fichier est une supervision faible et ne prouve pas la causalité. L'audit structurel a trouvé des signaux liés aux cibles, particulièrement l'ordre de sélection avant mélange; la baseline de cet ordre ne constitue donc pas une mesure indépendante de généralisation. Le pool est majoritairement dans le même paquet, et traces/extraits sont tronqués selon le protocole.

[INCONNU] La contamination éventuelle de Defects4J dans le pré-entraînement de Qwen n'a pas été mesurée. La vérité causale, la pertinence des citations, l'effet sur le temps de diagnostic et la performance en CI réelle restent inconnus. La revue humaine n'est pas effectuée.

[FAIT] Le gabarit humain est préparé dans `results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/LOCALIZATION_24_HUMAN_REVIEW_TEMPLATE_POSTSCORE_20261011.csv`; le dossier de revue avec traces, extraits, liens d'ID vérifiés et premier fichier BM25 est `results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/LOCALIZATION_24_SEMANTIC_REVIEW_PACKET_20261011.csv`. Les champs de jugement humain, reviewer et date restent vides. Le dossier ne lit pas les patchs. Il ne faut pas le présenter comme une revue humaine accomplie.

[INTERPRÉTATION] Maintenir le profil en **prototype**, garder la route désactivée et ne pas brancher l'adaptateur. Cette évaluation ne justifie ni l'activation produit ni une affirmation d'expertise.

## Artefacts reproductibles

- [FAIT] Scorer reproductible : `training_kaggle/score_localization_v2_frozen.py`.
- [FAIT] Préparation de la revue sémantique sans oracle : `training_kaggle/prepare_localization_v2_semantic_review.py`.
- [FAIT] Dossier de revue, champs de décision laissés vierges : `training_kaggle/results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/LOCALIZATION_24_SEMANTIC_REVIEW_PACKET_20261011.csv`.
- [FAIT] Résultats détaillés par cas : `training_kaggle/results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/localization-v2-postscore-analysis.json`.
- [FAIT] SHA256 des résultats JSON : `4e3a83919699d613a1a4db0a2d5568ff8e4a8e14afff4663de90d639d3b3ef46`.
- [FAIT] SHA256 du gabarit de revue humaine : `f715353c5f667b024bdecb05448891e02190e7b34d28c23b5f286a8e03c774a6`.
- [FAIT] Les générations brutes, les entrées, la consigne, le garde-fou, la route et le profil 2.03 ne sont pas modifiés.
