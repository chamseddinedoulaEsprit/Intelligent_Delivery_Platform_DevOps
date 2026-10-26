# Campagne des 15 profils restants — 12 octobre 2026

[FAIT] Kaggle a accepté la version 1 du kernel privé
https://www.kaggle.com/code/chamsdl/idp-selected-15-contract-pilots
à 10:34:59 UTC. Le contrôle suivant a retourné `RUNNING`.
Cela confirme l'exécution du kernel, pas encore celle des 15 étapes de train.

[FAIT] Le kernel prépare quinze adaptateurs séparés pour :
1.01, 1.02, 1.04, 2.01, 2.02, 2.03, 2.08, 3.03, 3.04, 3.05, 3.06,
4.02, 4.03, 4.04, 4.09.
1.07 reste dans son kernel distinct, resoumis en version 2 et également `RUNNING`.

## Portée exacte — changement par rapport à la campagne de données publiques

[FAIT] Pour répondre à la demande de lancer rapidement les quinze autres profils,
ces essais utilisent un curriculum SYNTHÉTIQUE de restitution des résultats
d'outils. Il ne s'agit pas des corpus fiables de cas réels initialement recherchés.
Les entrées sont des fixtures fictives et leurs variantes. Les décisions cibles
sont calculées avec les fonctions spécialisées du projet. Les sources, les entrées
complètes, les résultats complets et leurs empreintes sont conservés.

[FAIT] Chaque profil contient 32 conversations train, 8 validation et 8 test :
480 train, 120 validation et 120 test au total. Tous les exemples indiquent
`synthetic=true`, `training_approved=false`, absence de revue humaine et gabarits
apparentés entre partitions. Les identifiants de partition synthétiques ne sont
pas présentés comme des dépôts réels indépendants. Le statut demeure prototype.

[INTERPRÉTATION] Ces essais peuvent apprendre la réponse JSON et l'explication
prudente d'un calcul fourni. Ils ne démontrent ni prédiction métier, ni diagnostic
causal, ni généralisation à de vrais incidents. Le petit nombre d'exemples et
les gabarits partagés rendent leurs scores de test insuffisants pour juger
l'utilité en production. Une campagne sur des cas réels reste nécessaire.

## Contrôles réellement exécutés

[FAIT] Les décisions et sorties de chacun des 720 scénarios ont été recalculées
par les outils locaux et comparées aux sorties archivées. Les empreintes du
corpus et des sources ont été vérifiées. Les contrôles d'admission, de schéma et
de références passent. Aucun nom de reviewer ou approbation humaine n'a été ajouté.

[FAIT] Le tokenizer de la base exacte a mesuré les 720 conversations sans
chargement de poids du modèle. Les prompts font au maximum 380 tokens ; les
conversations et le budget de génération de 512 tokens respectent la limite
de 2 048. Aucun prompt n'est tronqué silencieusement.

[FAIT] Les quinze corpus réellement embarqués dans le notebook ont été extraits
localement sous forme d'octets puis inspectés : hashes et contrats valides.
Voir `submission-selected-15-contract-pilots-v2/BYTE_TRANSPORT_CHECK.json`.
La suite de 25 tests locaux passe. Elle ne mesure pas l'entraînement GPU.

## Entraînement prévu par le notebook soumis

Qwen/Qwen3-4B-Instruct-2507, révision exacte
`cdbee75f17c01a7cc42f958dc650907174af0554`.
NF4 double quantification, float16, LoRA rang 8/alpha 16, dropout 0.05,
learning rate 1e-4, deux époques, graine 42, batch 1 et accumulation 16.
GPU T4 demandé ; un seul GPU visible utilisé.

Chaque profil exécute deux étapes de smoke test, contrôle les gradients,
la modification des poids LoRA, le gel de la base et la mémoire, sauvegarde et
recharge l'adaptateur. Le train complet commence seulement si cette étape réussit.
Les subprocessus distincts évitent le mélange des adaptateurs entre profils.
Une base fraîche est rechargée après chaque smoke test.

Une erreur est enregistrée dans le journal du profil ; les profils suivants
continuent. Le kernel termine en erreur si au moins un profil échoue, en
conservant les résultats réussis. Aucune sortie invalide n'est réparée pour les
métriques. Les sorties base/adaptateur, tokens et motifs d'arrêt sont journalisés.
Aucune activation, fusion GGUF ou modification de la route n'est effectuée.

## Échecs antérieurs conservés

[FAIT] La construction v2 a rencontré un scénario cyclique 4.09 refusé par
l'outil DAG ; aucune cible n'a été inventée. Cette tentative est conservée avec
`FAILED.json`. La construction v3 utilise une branche acyclique à sa place.

[FAIT] Le run 1.07 version 1 a échoué avant le chargement du modèle sur
`Corpus hash mismatch: train`. Les JSONL Windows avaient été lus comme texte
puis réécrits avec fins de ligne Linux. Le transport a été corrigé en base64
des OCTETS d'origine. La vérification d'empreinte n'a pas été désactivée.
Les données et hyperparamètres 1.07 n'ont pas changé. Les sorties de l'échec
sont dans `results/selected-107-public-tool-attempt1-20261012/profile-run/`.

## Artefacts et suite

- Corpus : `datasets/selected-15-contract-curriculum-v3-20261012/`.
- Notebook réellement soumis : `submission-selected-15-contract-pilots-v2/training.ipynb`.
- Préparation, mesures et SHA256 : même dossier.
- Soumissions : `SUBMISSION.json` de chaque paquet, avec réponse Kaggle conservée.
- Sorties attendues : sous `/kaggle/working/idp-remaining-15-<date>/<profil>/results/train/adapter/`.

[INCONNU] Aucun nouvel adaptateur terminé ni score GPU n'est encore vérifié.
La prochaine action est de récupérer les sorties dans un NOUVEAU dossier,
vérifier `campaign-results.json`, les quinze journals et les empreintes,
et rapporter séparément les réussites et les échecs.
