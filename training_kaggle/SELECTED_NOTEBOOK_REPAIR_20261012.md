# Correction des notebooks sélectionnés — 12 octobre 2026

[FAIT] Les journaux des quinze profils de la campagne
`chamsdl/idp-selected-15-contract-pilots`, version 1, montrent tous
`RuntimeError: Missing or nonfinite adapter gradients` pendant le smoke.
Le message final du notebook regroupe ces échecs ; il ne constitue pas leur
cause. Ces journaux sont conservés sous
`results/selected-15-attempt1-diagnosis-20261012/`.

[INCONNU] Ce message ancien ne distingue pas gradients absents et non finis.
[INTERPRÉTATION] AMP/loss scaling float16 est une cause plausible.

[FAIT] Le trainer corrigé conserve NF4 double quantification / calcul float16,
avec paramètres LoRA float32, mais désactive AMP du Trainer. Les gradients
absents, nuls ou non finis restent bloquants et sont journalisés séparément.
Les deux générateurs de notebooks affichent maintenant les dernières causes
d'échec avec l'identifiant du profil. Les sources sont transportées en octets
base64, pour conserver les SHA256 entre Windows et Linux.

## État mesuré

| Profil / campagne | État au contrôle | Données |
|---|---|---|
| 1.07, kernel version 3 | COMPLETE | GitBugs : 191 train, 51 validation, 64 test |
| Ancienne campagne des quinze profils | ERROR | Scénarios synthétiques ; pas de relance métier |
| Nouvelle campagne réelle, version 1, profil 4.03 | QUEUED | NAB : 128 train, 32 validation, 32 test |
| Quatorze autres profils | Corpus non admis | Voir tableau des prérequis ci-dessous |

[FAIT] L'instant exact et la sortie du CLI sont conservés dans
`results/selected-repair-audit-20261012/kaggle-status.json`.
La soumission de 4.03 ne prouve pas que l'entraînement a démarré ou réussi.

[FAIT] 1.07 a exécuté 2 étapes de smoke puis 24 étapes d'optimisation sur
deux époques, sur Tesla T4. Les 24 contrôles de gradients ont passé ; les
poids LoRA ont changé. Mémoire GPU maximale allouée : 5 018 063 360 octets.
Les 33 fichiers du manifeste principal téléchargé et les deux manifestes
de sous-étapes sont conformes à leurs empreintes.

[FAIT] Sur les 64 exemples Spark, la conformité et l'acceptation passent
de 56/64 pour la base à 49/64 pour l'adaptateur. Les références exactement
sélectionnées passent de 1/64 à 25/64 ; les décisions exactes de 3/64 à 49/64.
Ce dernier score est limité par un test uniquement positif : chaque réponse
attendue est `retrieved`. Il ne mesure pas une capacité d'abstention.
[INTERPRÉTATION] Ces résultats ne justifient pas une promotion automatique.

## Données réelles et portée

[FAIT] GitBugs est téléchargé à la révision
`eadf2d6794990a1aaa26d0ae15391f29f8969301`, avec rapports et liens de doublons
publiés, licence CC BY 4.0 déclarée dans le README. Les projets train,
validation et test sont disjoints. Les explications restent des gabarits.
Source : [GitBugs, dépôt des auteurs](https://github.com/av9ash/gitbugs/).

[FAIT] NAB est téléchargé à la révision
`ea702d75cc2258d9d7dd35ca8e5e2539d71f3140`, avec licence MIT conservée.
Quatre séries AWS CloudWatch alimentent le train, deux séries AdExchange la
validation et deux séries Traffic le test. La sélection lexicographique et
les fenêtres non chevauchantes de 25 observations sont déclarées avant
l'acquisition des valeurs. Les cibles sont les sorties du détecteur existant
4.03, recalculées depuis 24 observations antérieures et la valeur courante.
Sources : [description des séries réelles](https://github.com/numenta/NAB/blob/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/data/README.md),
[licence conservée](https://github.com/numenta/NAB/blob/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140/LICENSE.txt).

[FAIT] L'entrée du modèle contient le résultat du calcul spécialisé. Ce
fine-tuning enseigne son explication et ses limites ; il n'entraîne pas le
calcul numérique du détecteur. Les labels officiels d'anomalies NAB ne sont
pas utilisés et aucun score NAB officiel n'est revendiqué.
[INCONNU] L'utilité de ce transfert vers des incidents CI n'est pas mesurée.
La corrélation au sein des séries, le faible nombre de séries, la possible
contamination du pré-entraînement et l'absence de revue sémantique humaine
limitent les conclusions. Les dépôts hébergeurs ne sont pas présentés comme
des projets indépendants : NAB est explicitement partitionné par famille
de métriques.

## Prérequis des quatorze profils restants

[FAIT] Aucun corpus utilisable n'a encore passé l'admission pour ces profils.
Les noms de datasets ci-dessous sont des pistes, pas des admissions.

| Profil | Données nécessaires / motif du blocage |
|---|---|
| 1.01 | Logs CI réels avec mécanisme de panne annoté ; LRTS / CI-Repair-Bench à convertir et vérifier |
| 1.02 | Historique avec caractéristiques disponibles avant le run, labels et dates ; un CSV de durées ne suffit pas |
| 1.04 | Tentatives répétées appariées au même commit, environnement, graine et ordre ; les labels IDoFT seuls ne suffisent pas |
| 2.01 | Actions réelles, contrôles de sauvegarde/restauration et politiques d'autorisation |
| 2.02 | Dossiers d'incidents avec observations et hypothèses vérifiables ; mapping RCAEval à examiner |
| 2.03 | Preuves de composants/configurations ; le corpus de localisation de fichiers a un autre contrat |
| 2.08 | Actions admissibles et politiques organisationnelles versionnées |
| 3.03 | Rapports scanner / SBOM datés et politique ; OSV/NVD seuls ne sont pas des rapports de scan |
| 3.04 | Paires réelles configuration attendue / observée, avec versions de référence |
| 3.05 | Fixtures IaC vérifiées, parsing et mapping aux règles ; Checkov / IaCSecBench à préparer |
| 3.06 | Lignes modifiées exécutables et couverture du même commit ; un label de bug ne suffit pas |
| 4.02 | DAG réels avec états, dépendances et validité du cache |
| 4.04 | Runs CI réels avec statut et durée, bornes temporelles vérifiables ; CI-Datasets à préparer |
| 4.09 | DAG réels et durées mesurées des jobs correspondants |

[INTERPRÉTATION] Remplacer ces observations par des scénarios fictifs permet
un test de format, mais ne répond pas à la demande de fine-tuning métier sur
datasets réels. Les anciens scénarios et leurs empreintes sont conservés.

## Fichiers et vérifications

[FAIT] Les corrections concernent `profile_campaign.py`,
`package_remaining_campaign.py`, `run_selected_campaign.py`,
`train_qlora.py`, le contrat `nab_corpus_contract.py` et le constructeur
`build_nab_interpretation.py`. Le trainer corrigé est embarqué dans les
nouveaux notebooks, sans modification des anciens paquets soumis.

[FAIT] Notebooks corrigés :

- `submission-selected-107-gitbugs-corrected-v4/training.ipynb` : prêt,
  non soumis pour éviter de répéter le run déjà terminé.
- `submission-selected-real-source-v1-20261012/training.ipynb` : campagne
  des profils admis, actuellement 4.03 seulement. Les quatorze blocages
  figurent dans `PREPARATION.json`. Soumission enregistrée dans `SUBMISSION.json`.

[FAIT] Le notebook de campagne compile et son bundle décodé a passé
l'admission dans un processus isolé, sans téléchargement de poids ni GPU.
Les 192 conversations NAB respectent le budget de 2 048 tokens avec 512
tokens de sortie réservés ; maximum de prompt : 349 tokens.

[FAIT] Les 33 tests ciblés passent : agents, corpus GitBugs, corpus NAB,
admission, distillation, corpus relus, registre et anciens scénarios.
Les tests NAB refusent un résultat falsifié, une empreinte invalide,
une fausse partition et une provenance synthétique.

[FAIT] Nouveau kernel privé :
[IDP Selected Real Source QLoRA](https://www.kaggle.com/code/chamsdl/idp-selected-real-source-qlora).
[INCONNU] Résultats d'entraînement de 4.03 encore indisponibles.
[INTERPRÉTATION] Prochaine action : récupérer son résultat, vérifier les
empreintes, gradients et comparaison appariée avant toute utilisation.
Statut des adaptateurs : prototypes, aucune activation dans l'application.
