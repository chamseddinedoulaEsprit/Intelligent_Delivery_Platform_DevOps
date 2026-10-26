# Profil local de localisation de code

Ce profil est volontairement distinct du profil historique `2.03` qui localise
des composants et configurations. Il décrit l'expérience Qwen de localisation
de fichiers et n'active pas la route automatiquement.

## Modèles séparés

- Référence : `idp-qwen3-code-localization-base:q4_k_m`
- Expérimental : `idp-qwen3-code-localization-weak-v1:q4_k_m`

Les tags sont nouveaux. Le script de création doit refuser un tag déjà présent
au lieu de remplacer un modèle installé. Créer et tester la base seule avant
de créer l'adaptateur fusionné. L'adaptateur est supervisé par chevauchement
avec les fichiers de patch ; il n'a pas démontré de gain et n'est pas validé
comme expert.

## Utilisation dans l'application

Le backend lit `IDP_CODE_LOCALIZATION_OLLAMA_MODEL` et `IDP_OLLAMA_URL`.
Configurer ces variables uniquement pour le processus de l'application quand
le tag local a été créé et vérifié. Sans tag, le backend dédié reste fermé avec
HTTP 503. Ne pas changer le profil historique ni activer cette route pour les
autres idées.

Le serveur Ollama sait streamer ses réponses, mais le handler applicatif
`POST /api/code-localization` retourne actuellement une réponse JSON complète
et applique le garde-fou après génération. Le streaming de l'interface doit
être ajouté séparément, en distinguant les fragments provisoires du résultat
final accepté par le garde-fou.

## Limite actuelle

Les GGUF locaux ne sont pas encore construits/importés. Le paquet
`training_kaggle/kaggle-local-qwen3-base-gguf/` prépare la conversion de la
base seule depuis la révision Hugging Face exacte. Il ne contient aucune étape
d'entraînement ni de fusion d'adaptateur. La fusion de l'adaptateur faible sera
un second artefact et un second tag, seulement après vérification de la base.

Le GGUF Q4_K_M importé dans Ollama est une quantification d'inférence. Il ne
reproduit pas l'évaluation Hugging Face : l'adaptateur a été entraîné en NF4,
et sa fusion éventuelle dans des poids BF16 avant quantification change le
chemin numérique. Le profil reste `prototype`, désactivé par défaut.

Après conversion Kaggle, importer sans écraser les tags existants :

```bash
cd ~/qwen3-base-import
ollama create idp-qwen3-code-localization-base:q4_k_m -f Modelfile
ollama show idp-qwen3-code-localization-base:q4_k_m
```

Le Modelfile doit pointer vers le GGUF local (`FROM ./qwen3-4b-instruct-2507-bf16-q4_k_m.gguf`).
Le dossier et le GGUF doivent rester accessibles pendant `ollama create`.
Tester d'abord directement via Ollama avec `training_kaggle/localization_prompt_c_v1.txt`;
la route applicative demeure désactivée tant que le tag et le test ne sont pas
confirmés. L'inférence GPU n'est pas encore vérifiée : le dernier journal
Ubuntu signalait l'absence de `llama-server` pour la découverte GPU et un
fallback CPU.

## Mise à jour — prototype Ollama local (12 octobre 2026)

La base `idp-qwen3-code-localization-base:q4_k_m` est installée et son smoke test `ollama run ... "Réponds uniquement par : OK"` a réussi dans Ubuntu WSL. Elle reste un Qwen de base quantifié, sans fine-tuning.

Pour ouvrir l'interface séparée de localisation de fichiers dans le code : depuis Ubuntu WSL, à la racine du dépôt, lancer `bash lab/local-code-localization/start_app.sh`, puis ouvrir `http://127.0.0.1:8005`. La page réutilise le jeton opérateur local. Le script configure explicitement le tag Qwen de base et l'URL Ollama locale pour ce processus uniquement. La route et le profil métier historique 2.03 restent distincts.

Le lanceur refuse maintenant de démarrer si `nvidia-smi` ne voit pas de GPU NVIDIA, demande l'offload GPU (`num_gpu=-1`), chauffe le modèle puis vérifie que `/api/ps` indique de la VRAM utilisée avant d'ouvrir l'application. Les réponses applicatives demandent aussi `num_gpu=-1`. Ollama peut toutefois répartir des couches sur CPU si toute la charge ne tient pas en VRAM ; vérifier `ollama ps` pour le partage exact. Le dernier relevé fourni par l'opérateur nommait une RTX 3050 4 Go, pas une RTX 2050 ; le nom détecté au prochain démarrage fait foi.

Dans le tableau de bord, le panneau « QWEN LOCAL » est placé en haut et affiche le tag effectivement utilisé après la requête. Les cartes d'idées, notamment le profil historique 2.03, restent leurs propres démonstrations et n'appellent pas ce panneau.

Dans le panneau « localisation de défauts dans le code », remplacer le JSON exemple par une trace, des preuves avec identifiants et une liste de chemins candidats source. Cette première intégration attend que l'opérateur fournisse ces éléments : elle ne scanne pas automatiquement le dépôt. Les résultats n'autorisent jamais une exécution ou l'application d'un correctif ; les sorties non conformes sont rejetées par le garde-fou et une revue humaine reste nécessaire. Le profil conserve le statut prototype.
