# Export GGUF de la base Qwen3 pour Ollama

Cette campagne produit seulement la base Qwen3, sans adaptateur ni fine-tuning.
Elle télécharge la révision HF figée, convertit en GGUF BF16 et quantifie en
Q4_K_M avec llama.cpp épinglé. Les cellules vérifient les révisions, refusent
un commit llama.cpp sans support de `Qwen3ForCausalLM`, testent le GGUF puis
écrivent un manifeste SHA256 et une archive pour rapatriement.

## Soumission et exécution

Depuis ce dossier, avec Kaggle CLI authentifié :

```powershell
kaggle kernels push -p training_kaggle/kaggle-local-qwen3-base-gguf
kaggle kernels status chamsdl/idp-qwen3-code-localization-base-gguf
```

Le notebook demande l'accès Internet et un GPU T4. L'exécution sur Kaggle est
distincte de l'inférence : après téléchargement de l'artefact, Ollama tourne
localement dans Ubuntu. Le tag local prévu ne remplace aucun tag existant.

## Import Ollama dans Ubuntu

Après avoir décompressé `ollama-qwen3-base-q4km.zip` dans un dossier neuf et
vérifié son manifeste SHA256, crée `Modelfile` à côté du GGUF :

```text
FROM ./qwen3-4b-instruct-2507-bf16-q4_k_m.gguf
PARAMETER temperature 0
PARAMETER seed 42
PARAMETER num_ctx 4096
```

Puis :

```bash
ollama create idp-qwen3-code-localization-base:q4_k_m -f Modelfile
ollama show idp-qwen3-code-localization-base:q4_k_m
```

Le démarrage Ollama fourni précédemment signalait l'absence du binaire
`llama-server` lors de la découverte GPU. Le premier test pourra donc utiliser
le CPU ; une accélération GPU ne sera revendiquée qu'après vérification.

L'adaptateur faiblement supervisé reste hors de ce notebook. Une éventuelle
fusion sera un artefact séparé, après validation de cette base, et ne sera pas
équivalente à l'évaluation HF NF4 (entraînement NF4, fusion BF16, quantification
Q4_K_M).

## Correction v5 — espace de sortie Kaggle

La version 4 a échoué pendant `zipfile.write` avec `OSError: [Errno 28] No space left on device` : l'archive tentait de dupliquer le GGUF final (~2,4 Go) sur le volume de sortie. La version 5 ne crée plus d'archive. Télécharge directement depuis les sorties Kaggle le GGUF, `manifest.json`, `Modelfile` et les journaux. Les poids HF et le GGUF BF16 sont temporaires sous `/tmp` et supprimés après quantification ; seul le GGUF Q4_K_M reste dans `/kaggle/working` avec les petits artefacts de vérification.
