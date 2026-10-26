# État du déploiement local — 11 octobre 2026

## État vérifié depuis les sorties fournies par l'utilisateur

- Ollama répond sur `127.0.0.1:11434`, version `0.40.3`.
- Tags repérés : `qwen2.5:3b` est le seul tag contenant « qwen » dans la
  recherche fournie. Le tag inspecté `idp-review-4-10:6191b4b7a7ce` est
  Llama 3.1 8B Q4_K_M, et ne correspond pas à Qwen3.
- Le journal de `ollama serve` indique un échec de découverte GPU :
  `llama-server binary not found`; le calcul annoncé est CPU. Le modèle Qwen3
  visé n'est pas encore importé.
- La machine Ubuntu rapportée a 7,4 GiB de RAM et 4 GiB de VRAM. La fusion BF16
  ordinaire de la base et de l'adaptateur ne tient pas dans cette RAM ; la
  conversion est donc préparée sur Kaggle, puis le GGUF sera rapatrié pour
  l'inférence locale.

## Artefacts préparés

`training_kaggle/kaggle-local-qwen3-base-gguf/conversion.ipynb` convertit la
base seule `Qwen/Qwen3-4B-Instruct-2507` à la révision
`cdbee75f17c01a7cc42f958dc650907174af0554` en GGUF BF16, puis quantifie en
`Q4_K_M`. Il vérifie au démarrage que le commit llama.cpp épinglé contient le
convertisseur `Qwen3ForCausalLM`; il s'arrête si ce contrôle échoue. Il produit
les empreintes du GGUF et un manifeste. Aucun adaptateur n'est chargé ou fusionné.

Le notebook privé Kaggle `https://www.kaggle.com/code/chamsdl/idp-qwen3-code-localization-base-gguf`
version 2 est maintenant en statut `ERROR` selon `kaggle kernels status`.
Aucun fichier `.gguf` ni `manifest.json` n'est présent dans les sorties
récupérées. Le seul contenu retourné est un dossier `llama.cpp` (environ
39,6 MB), probablement copié de l'espace de travail du notebook ; la cause du
statut ERROR n'est pas encore connue et ne doit pas être déduite de ce contenu.
Aucun GGUF Qwen3 n'a été importé sur Ubuntu. Le tag Ollama prévu est
`idp-qwen3-code-localization-base:q4_k_m`, distinct de tous les tags existants.

## Étapes après exécution Kaggle

1. Télécharger l'artefact `ollama-qwen3-base-q4km.zip` depuis les sorties Kaggle.
2. Dans Ubuntu, décompresser dans un nouveau dossier, vérifier le SHA256 du
   GGUF avec le manifeste, puis créer un Modelfile `FROM ./...gguf`.
3. Importer avec `ollama create idp-qwen3-code-localization-base:q4_k_m -f Modelfile`.
4. Vérifier le tag et faire le test de format avec la consigne C figée avant de
   configurer le processus applicatif. Garder le profil en statut `prototype`.

La route applicative et le profil historique `2.03` ne sont pas modifiés ni
activés. Le backend applicatif existant est bufferisé ; le streaming Ollama
n'est pas encore transmis par cette route.
