# Entraînement Llama sur Kaggle depuis VS Code

Ce dossier prépare un vrai entraînement QLoRA et un test indépendant. Aucun entraînement n'a été exécuté localement ; aucun adaptateur expert n'est encore disponible. Le GPU et les accès de votre compte restent à vérifier.

## 1. Préparer les accès

- Sur Hugging Face, demander l'accès à `meta-llama/Llama-3.1-8B-Instruct` et accepter ses conditions. Le modèle Ollama local n'est pas le checkpoint Transformers utilisé ici.
- Dans un notebook Kaggle **privé**, activer Internet et un GPU disponible. Cette recette utilise un seul GPU, même si Kaggle en expose deux. Commencer avec longueur 1024/rank 8 ; une mémoire suffisante n'est pas garantie avant mesure.
- Dans Kaggle Secrets, créer `HF_TOKEN` avec un jeton Hugging Face en lecture et autoriser ce notebook à l'utiliser. Ne jamais coller le jeton dans une cellule ou dans Git.
- Extension identifiée et inspectée localement : **Kaggle Studio, DataQuanta, version 1.2.4**. Elle transmet le notebook à Kaggle ; ce n'est pas un kernel GPU local. Ne pas utiliser « Run All » sur le Python Windows en pensant exécuter sur Kaggle.

### Commandes Kaggle Studio à utiliser

1. Dans VS Code : `Ctrl+Shift+P` → `Kaggle: Sign In`, puis `Kaggle: Check API Status`. Entrer les identifiants uniquement dans l'interface de l'extension.
2. Ouvrir **le dossier training_kaggle comme workspace séparé**, pour éviter de transmettre le dépôt et auth.json.
3. `Kaggle: Init Project` puis ouvrir `IDP_QLORA_KAGGLE.ipynb`. Vérifier les métadonnées : notebook privé, GPU, Internet, code_file correct.
4. `Kaggle: Attach Dataset` pour les trois splits réels. Renseigner DATA_ROOT dans le notebook.
5. Ouvrir le notebook dans Kaggle pour autoriser le secret HF_TOKEN, sélectionner un GPU disponible et vérifier les paramètres de compte. T4 ou P100 peuvent servir au premier essai ; ne pas présumer qu'une carte plus rapide donne une meilleure qualité. La recette choisit fp16 si bf16 n'est pas supporté.
6. `Kaggle: Run Current Notebook` pour transmettre et exécuter, puis suivre Runs et les logs. `Kaggle: Download Outputs` pour récupérer l'adaptateur et les résultats.

L'extension ne permet pas à cet assistant d'accepter les conditions Meta/Hugging Face à votre place. Sans accès aux poids, le téléchargement et le training échoueront. Le secret doit être disponible lors du lancement distant ; vérifier cela avant de consommer un long run.

## 2. Fournir un corpus

Créer un dataset Kaggle **privé** contenant `train.jsonl`, `validation.jsonl`, `test.jsonl` et l'attacher au notebook. Renseigner le chemin réel affiché sous `/kaggle/input/` ; aucun slug n'est supposé.

Chaque ligne suit le format des exemples dans `docs/EXEMPLES_CONVERSATIONS_16_20261008.jsonl` : une conversation system/user/assistant, l'answer assistant en JSON avec task/decision, identités, provenance, decision_at et available_at. Pour un corpus admis, exiger en plus :

```json
{
  "synthetic": false,
  "training_approved": true,
  "annotation_provenance": "human_reviewed",
  "source_artifact": "reference-reelle-a-l-artefact",
  "label_available_at": "date-reelle-avec-fuseau"
}
```

Ces valeurs doivent refléter une revue et des données réelles, pas être changées pour contourner le contrôle. Les familles restent séparées entre partitions et les labels train sont connus avant les décisions validation, puis validation avant test. Auditer aussi clones, projets et contamination inter-datasets ; le script ne prouve pas la vérité des métadonnées.

Le notebook propose séparément un **smoke test fictif** de six exemples diagnostic. Il permet de vérifier GPU, tokenisation, entraînement et sauvegarde. Il ne crée pas un modèle expert et ne valide pas la généralisation. Le mode normal refuse les 32 exemples fictifs.

## 3. Exécuter

Ouvrir `IDP_QLORA_KAGGLE.ipynb` dans VS Code, puis l'importer/synchroniser via l'extension Kaggle identifiée ou l'import de notebook Kaggle. Exécuter les cellules dans l'ordre : dépendances, GPU/secret, configuration, validation, entraînement et test.

Le notebook embarque une copie du script de ce dossier pour fonctionner sans téléchargement du dépôt. Après modification du script, régénérer le notebook avec `python training_kaggle/build_notebook.py`.

Le script peut aussi s'exécuter sur un environnement Linux CUDA compatible :

```bash
python train_qlora.py --data CHEMIN_REEL_DES_SPLITS --out NOUVEAU_DOSSIER --inspect-only
python train_qlora.py --data CHEMIN_REEL_DES_SPLITS --out NOUVEAU_DOSSIER
```

Les dépendances sont fixées comme point de départ, mais leur compatibilité GPU Kaggle n'a pas encore été exécutée. La recette utilise `transformers.Trainer` avec masque explicite des tokens utilisateur ; TRL n'est pas nécessaire pour ce premier essai. Les poids de base sont gelés, les paramètres LoRA sont entraînés.

## 4. Depuis VS Code avec la CLI officielle, en alternative à l'extension

Après installation et authentification de la CLI Kaggle dans un environnement distinct, créer les métadonnées avec `kaggle kernels init -p training_kaggle`. Renseigner votre identifiant, le notebook comme `code_file`, `kernel_type=notebook`, `is_private=true`, `enable_gpu=true`, `enable_internet=true` et les sources de datasets réelles. Attacher le secret via Kaggle et vérifier sa disponibilité ; ne pas supposer qu'un push transporte les secrets.

```text
kaggle kernels push -p training_kaggle
kaggle kernels status VOTRE_COMPTE/VOTRE_NOTEBOOK
kaggle kernels output VOTRE_COMPTE/VOTRE_NOTEBOOK -p CHEMIN_LOCAL_DES_RESULTATS
```

Ces commandes transmettent du code au compte Kaggle et peuvent consommer le quota GPU. Elles sont documentées mais n'ont pas été exécutées par l'assistant. Ne pas envoyer auth.json ni le dépôt complet : uniquement le notebook et les données explicitement choisies.

## 5. Résultats et retour sur le PC

Le dossier de sortie contient adapter/, manifest.json, checkpoints/, training_metrics.json, validation_metrics.json, test_generations.jsonl et test_metrics.json. Conserver l'ensemble en output d'une version Kaggle pour éviter la perte à la fin de session, puis télécharger sur le PC.

Une loss faible ne valide pas un expert. Le test rapporte le format, l'accord de décision avec les annotations et les IDs exacts ; il conserve les réponses erronées. Une revue humaine des explications, abstentions et preuves reste nécessaire. Les chiffres sur six exemples fictifs restent un test de mécanique.

Tester ensuite l'adaptateur sur le PC avec PEFT et un environnement compatible, ou préparer un export compatible Ollama/GGUF après vérification du modèle et de l'outil de conversion. Le dossier adapter/ seul n'est pas un modèle GGUF directement importable. Ne pas remplacer automatiquement les profils locaux ni modifier leurs preuves historiques.

Objectif réaliste pour la validation : un adaptateur diagnostic réellement entraîné et évalué, les 16 fonctions dans une architecture hybride, et un bilan honnête des tâches non apprises. Seize adaptateurs experts validés ne peuvent pas être promis sans corpus, ressources et résultats.

Sources : [Kaggle notebooks](https://www.kaggle.com/docs/notebooks), [CLI kernels](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md), [métadonnées](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md), [PEFT quantification](https://huggingface.co/docs/peft/developer_guides/quantization).
