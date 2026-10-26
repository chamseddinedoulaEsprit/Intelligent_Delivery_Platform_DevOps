# Profil 4.04 — raccordement de Qwen de base

[FAIT] Demande autorisant l'utilisation de Qwen si les contrôles le permettent. Le raccordement dans `model_workflow/review_v21.py` concerne uniquement 4.04. Il sélectionne Qwen après création d'un reçu d'activation attestant un contrôle local réussi. Avant cela, la configuration Llama existante reste sélectionnée.

[FAIT] Tag choisi : `idp-qwen3-code-localization-base:q4_k_m`. Il contient la base et peut aussi servir à 4.04 avec un message système explicite ; son nom ne lui confère pas une spécialisation. Aucun adaptateur 4.04 n'est utilisé.

[FAIT] Le message système du nouveau module a été comparé au message gelé de la v2 Hugging Face : égalité exacte. Le contrat comprend task, decision, evidence_ids, explanation, next_check et authorizes_execution. Contrôles locaux : schéma strict, identifiant fourni, accord avec le résultat calculé, authorizes_execution=false, rejet des sorties tronquées, JSON strict sans réparation. Paramètres : température 0, seed 42, contexte 2048, sortie 512 tokens. Les nombres et la pertinence sémantique des explications restent à revoir humainement.

[FAIT] Empreinte du GGUF présent dans le dépôt recalculée : `f7f98ed2ba0fd75e817b9d5de6cf592caf3da36f6e4d850c8cc907e388b5bdb5`. Le manifeste indique la révision `cdbee75f17c01a7cc42f958dc650907174af0554`, conversion bf16, Q4_K_M, sans adaptateur. Ce chemin n'est pas équivalent à HF NF4.

[FAIT] Inspection GET de l'instance Ollama accessible : trois tags pour 1.07, 3.05 et 4.03, mais pas le tag de base requis. Tentative normale d'accès WSL : échec `WSL/Service/CreateInstance/E_ACCESSDENIED`. Aucun contournement, téléchargement, import ou appel de génération réel effectué.

[FAIT] `python -m unittest discover -s tests_explainers -v` : 54 tests, OK. Huit nouveaux tests couvrent le contrat 4.04, les paramètres, les refus, le routage, l'absence d'activation, l'échec de transport et le refus d'une mauvaise révision avant import. Clients simulés. Une commande de régression élargie a été interrompue alors qu'elle restait sur le premier test 1.07 ; elle n'est pas présentée comme réussie.

[FAIT] Vérification finale : settings.enabled=false ; alias actuel de 4.04 : `idp-review-4-04:0cdef722e033`. Aucun reçu d'activation créé.

## Action à exécuter dans Ubuntu depuis la racine du dépôt

```bash
.venv-wsl/bin/python -m model_workflow.install_profile_404_base
```

[FAIT] Ce script vérifie la révision déclarée et le SHA256 épinglé du GGUF existant, importe localement ce fichier avec Ollama, puis effectue un seul contrôle de contrat sur un exemple manuel hors cohortes. Les requêtes et sorties brutes sont conservées sous artifacts/. Aucune relance ni réparation. Il active 4.04 seulement après réussite et enregistre le digest Ollama. Il ne télécharge rien et refuse de remplacer un reçu d'activation existant.

[INCONNU] L'import réel, le contrôle de format et le fonctionnement dans le serveur Ubuntu n'ont pas été exécutés. Après réussite, recharger le catalogue de l'application ; les métadonnées de profil sont lues à chaque appel. Si le processus sert une ancienne version du code, son redémarrage sera nécessaire. Statut : prototype. Les 57 cas HF sont diagnostiques et ne démontrent pas une supériorité du fine-tuning.
