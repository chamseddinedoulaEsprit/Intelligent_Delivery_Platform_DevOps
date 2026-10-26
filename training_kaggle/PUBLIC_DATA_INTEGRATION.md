# Intégration des sources publiques — 9 octobre 2026

Base partagée : Qwen/Qwen3-4B-Instruct-2507. Les modèles numériques,
scanners et politiques restent responsables de leurs propres décisions.

## État effectif

- RCAEval RE2-SS : corpus préparé de 90 incidents, 120/30/30 conversations,
  deux tâches liées par incident. Campagne Kaggle terminée. Labels de service
  officiels, pannes injectées, explications par gabarit prudent. Voir RCAEVAL_RUN.md.
  Résultats récupérés : localisation 12/15, service candidat 15/15,
  JSON valide 30/30. Il y a 15 incidents indépendants et deux vues par incident.
  La précision causale des explications reste non évaluée. Le fichier historique
  process_result.json contient un scope synthétique erroné ; manifest.json et
  test_metrics.json indiquent le régime benchmark correct. Le générateur a été
  corrigé pour les prochaines soumissions, sans modifier les sorties historiques.
- Defects4J : métadonnées de bugs, correctifs et tests déclencheurs récupérés
  à une révision figée ; 134 cas candidats dans annotation_queue.jsonl.
  Il faut encore récupérer le code défectueux et les traces d'échec, vérifier
  la licence de chaque projet et annoter la réponse. Un correctif décrit une
  modification observée ; il ne prouve pas un classement de remédiations.
- IDoFT : six tables officielles récupérées et colonnes inspectées. Les trois
  tables principales contiennent 8075 entrées Maven, 1029 Gradle et 1618 Python.
  Ces nombres ne sont pas des exemples SFT prêts ni un décompte dédupliqué.
  Récupérer le code au SHA indiqué et des cas stables comparables avant de
  construire une classification équilibrée. Ne pas mettre Category/Status
  dans l'entrée lorsque ces champs sont la cible.
- LogHub : petits échantillons HDFS/BGL bruts et structurés récupérés.
  Ces échantillons servent à inspecter le format ; les labels d'anomalie et
  les explications doivent être vérifiés séparément.
- GHALogs : documentation officielle conservée, échantillon de logs déjà
  inspecté dans datasets/raw/ghalogs. Les annotations restent en attente.
- BugSwarm : documentation et notice de licence du dépôt récupérées.
  Les paires fail/pass et leurs logs ne sont pas encore récupérés dans ce lot.
  La licence de l'outillage ne remplace pas celle des projets sous-jacents.

Les révisions, tailles et SHA256 sont dans chaque source.json ; inventory.json
contient les nombres réellement inspectés. Les fichiers bruts sont conservés.

## Commandes reproductibles

Acquisition bornée, dans un nouveau dossier :

```powershell
python -m training_kaggle.acquire_public_sources --out training_kaggle/datasets/public-sources-NOUVELLE_VERSION
```

Assembler les annotations approuvées en utilisant le contrat existant
de build_reviewed_corpus.py :

```powershell
python -m training_kaggle.assemble_public_corpus --input CHEMIN_ANNOTATIONS_VERIFIEES.jsonl --out training_kaggle/datasets/public-reviewed-v1
python -m training_kaggle.train_qlora --data training_kaggle/datasets/public-reviewed-v1 --out CHEMIN_NOUVEL_EXPERIMENT --inspect-only
```

L'assembleur refuse les dépôts et les prompts identiques répartis entre
partitions. L'admission vérifie les annotations approuvées, la provenance,
les familles et les dates. Les données de benchmark et les exemples
synthétiques conservent leurs régimes distincts ; ils ne deviennent pas des
annotations humaines par fusion de fichiers.

## Critères de validation

Comparer base et adaptateur sur le même test figé. Rapporter les résultats
par tâche, les incidents indépendants, les preuves correctement citées,
les sorties invalides et une revue humaine des explications. Pour RCAEval,
deux conversations d'un incident ne comptent pas comme deux incidents
indépendants. L'intégration des sources ne constitue pas une validation
d'expertise et aucune nouvelle campagne multitâche publique n'est encore lancée.
