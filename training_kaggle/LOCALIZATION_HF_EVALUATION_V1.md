# Évaluation Hugging Face Qwen — préparation v1 (2026-10-10)

## État

Notebook Kaggle préparé ; **aucune nouvelle génération n’a été exécutée** dans
cette préparation. Ce protocole mesure Qwen et les consignes sur la validation
figée ; il ne mesure pas la route Ollama ou `/api/code-localization`.

Le notebook est `kaggle-localization-hf-eval-v1/evaluation.ipynb`. Il faut
l’importer dans Kaggle, attacher en entrée la sortie/dataset contenant le
corpus v3 et l’adaptateur, puis exécuter toutes les cellules sur Tesla T4.
Le code ne présume pas de chemin sous `/kaggle/input` : il sélectionne les
artefacts par SHA256 et s’arrête si les empreintes attendues ne sont pas
trouvées.

## Artefacts gelés utilisés

- Modèle HF : `Qwen/Qwen3-4B-Instruct-2507`, révision
  `cdbee75f17c01a7cc42f958dc650907174af0554`. Le notebook vérifie le commit
  chargé pour le tokenizer et chaque chargement du modèle.
- Adaptateur local récupéré :
  `results/localization-weak-patch-v1-completed-v2/adapter/`.
- SHA256 de `adapter_config.json` :
  `9e0179f34974a99cc395867443a42d68b8c9d6dbf53a466978e5297bfe823735`.
- SHA256 de `adapter_model.safetensors` :
  `872dfce79cb715c4b8c66a5105196eb566568d3f11bcf229e079d33b4df5ccf8`.
- Validation immuable :
  `datasets/localization-weak-patch-v3/validation.jsonl`, 8 exemples,
  empreinte `71b9db791af55811b06a9de8df725d84d2954bc1f6d312f032deda6b0e29b8f8`.
  Les exemples ont le même contenu pour base et adaptateur. La cible
  `weak_target_files` demeure hors du message utilisateur.

## Paramètres prévus et journalisation

Le trainer utilise NF4, double quantification, calcul `float16`, poids
`float16` et attention eager. L’évaluateur reprend ces mêmes choix (le
précédent évaluateur historique choisissait `bfloat16` sur certains GPU, ce
qui n’est pas utilisé ici).

Le décodage prévu est déterministe : seed 42, `temperature=0`,
`do_sample=False`, un faisceau. Le prompt est limité à 2048 tokens, mesuré
après application du chat template. Toute entrée plus longue arrête le run ;
aucune troncature n’est appliquée. La génération a une limite distincte de
256 nouveaux tokens.

Chaque sortie brute, son SHA256, le JSON analysé, la conformité sans réparation,
les validations de fichier/preuve, `authorizes_execution`, la décision du
garde-fou, `rejected_by_guard` et `model_abstained` sont conservés. Les mesures
incluent des intervalles bootstrap par projet, les baselines premier candidat,
BM25 et aléatoire, les cas discordants appariés, ainsi qu’un gabarit de revue
humaine laissé en attente.

## Conditions

- A : consigne actuelle conservée dans
  `evaluate_frozen_localization.SYSTEM`.
- B : consigne détaillée avec exemple JSON valide, liste explicite des chemins
  candidats et identifiants de preuves autorisés, exigence de citation et règle
  d’abstention.
- C : B avec décodage JSON Schema via `lm-format-enforcer`, seulement si le
  paquet est déjà installé et si son intégration Transformers accepte un
  contrôle préalable. Il n’est pas installé automatiquement ; sinon C est
  écrit `not_executed`.
- Abstention : 24 variantes synthétiques obtenues par retrait de candidats et/ou
  preuves, dérivées des 8 dossiers de validation. Ce sont 24 prompts mais
  seulement 8 cas parents indépendants ; le rapport les étiquette synthétiques.

La présence de `jsonschema>=4.23,<5` est ajoutée à
`training_kaggle/requirements.txt`; le notebook l’installe avec les dépendances
et vérifie son import avant le script. Le `.venv` local n’a pas cette
dépendance installée. Les résultats Kaggle indiqueront la version effectivement
chargée.

## Vérifications locales

- Py-compile de l’évaluateur, du constructeur notebook et des tests : réussi.
- 6 tests ciblés lancés avec `unittest`, dont séparation cible/prompt, hashes
  d'artefacts, générations synthétiques d'abstention, baselines déterministes,
  découverte des entrées par hash et refus fail-closed si `jsonschema` manque : réussis.
- Les cellules de code du notebook compilent ; les fichiers de garde-fou et
  d’évaluation nécessaires sont embarqués.
- Exécution modèle sur Kaggle, révision effectivement chargée, compatibilité
  de C, longueurs réelles, génération A/B/C et métriques : **non vérifiées**
  tant que le notebook n’est pas exécuté sur le runtime T4.

Les anciennes générations et rapports sont conservés. Le notebook écrit un
nouveau dossier horodaté sous `/kaggle/working`, avec un ZIP et les empreintes
de sortie. Aucun résultat de ce protocole ne doit être comparé aux résultats
Ollama : ce sont des chemins d’évaluation différents.
