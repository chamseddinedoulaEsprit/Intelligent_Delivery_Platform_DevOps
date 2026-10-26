# Intégration expérimentale du résultat 1.07 — 12 octobre 2026

[FAIT] L'utilisateur a demandé l'intégration du résultat 1.07 dans
l'application pendant l'exécution de l'autre profil. Le résultat source est
le run GitBugs version 3 terminé, pas l'ancien run synthétique ni le smoke.
Ses fichiers sont dans
`training_kaggle/results/selected-107-attempt3-diagnosis-20261012/idp-profile-1-07-20261012T111719Z/train/`.

[FAIT] Le code d'intégration choisit un tag distinct :
`idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m`.
Seul le profil 1.07 peut emprunter ce chemin. Les autres profils utilisent
leur branchement existant. L'activation se fait après import et contrôle de
format, via `lab/local-profile-107/activation.json`, avec le digest du modèle
réellement importé. Cette activation n'est pas encore faite.

## Conversion

[FAIT] Le notebook `training_kaggle/submission-profile107-gguf-v1-20261012/conversion.ipynb`
a été soumis au kernel privé
[IDP Profile107 GitBugs GGUF](https://www.kaggle.com/code/chamsdl/idp-profile107-gitbugs-gguf).
Il monte la sortie du run 1.07 et vérifie les SHA256 exacts de
`train/adapter/adapter_config.json` et `adapter_model.safetensors` avant
de télécharger la base. Il exclut le checkpoint du smoke.

[FAIT] La base est téléchargée à la révision
`cdbee75f17c01a7cc42f958dc650907174af0554`, fusionnée en bf16 sur CPU avec
PEFT, puis convertie avec le commit llama.cpp
`a9d27ac693ff0a1d3cba449c912c2b891904a4c7` et quantifiée en Q4_K_M.
Le notebook ne réentraîne pas et ne publie pas le modèle. Le kernel utilise
le CPU pour laisser le GPU disponible à la campagne en cours.

[FAIT] Le protocole garde la base, la fusion et le GGUF bf16 en fichiers
temporaires ; seule la version Q4_K_M, les diagnostics et les empreintes sont
publiés comme sortie Kaggle. Il ne crée pas de ZIP redondant.
[INCONNU] Réussite finale de cette conversion au moment de la rédaction.

## Contrat d'inférence

[FAIT] `profile_107.py` reprend le message système du corpus GitBugs et
son schéma réel à six champs : `task`, `decision`, `evidence_ids`,
`explanation`, `next_check`, `authorizes_execution`.
Le format historique à `claims` n'est pas imposé à cet adaptateur.
La sortie brute est conservée et validée avant toute projection d'affichage.
`reason` dans l'interface provient explicitement de `explanation` ; aucune
affirmation `claims` n'est fabriquée.

[FAIT] Les documents disponibles avant `decision_at` seulement sont fournis,
avec leurs identifiants réels. Les résumés sont plafonnés à 512 caractères et
ce plafonnement est indiqué. Les scores et décisions du moteur de recherche
ne sont pas fournis comme réponse attendue. Le tokenizer local de la révision
exacte mesure le prompt ; un dépassement du budget 2 048 avec 512 tokens
réservés bloque l'appel sans tronquer. Paramètres : génération déterministe,
graine 42, 512 tokens maximum. Pas de décodage contraint ajouté.

[FAIT] Les sorties tronquées, le JSON invalide, une citation absente du pool,
un `retrieved` sans référence ou `authorizes_execution=true` sont rejetés.
Les réponses brutes, compteurs de tokens et motifs d'arrêt restent dans les
résultats. Un modèle absent ou un digest modifié bloque l'appel : aucun
remplacement silencieux par la base ou Llama. Les abstentions du modèle sont
distinctes des rejets.

## Installation finale sur Ubuntu

[FAIT] Le contrôle local a échoué : `127.0.0.1:11434` refuse la connexion
et WSL retourne `Wsl/Service/E_ACCESSDENIED`. Aucune installation ou
inférence locale de l'adaptateur n'a pu être exécutée ici. Aucun contournement
de cet accès n'a été tenté.

Après récupération du répertoire de sortie de conversion, depuis la racine
du projet dans Ubuntu et son environnement Python :

```bash
python -m model_workflow.install_profile_107 --export "/chemin/ollama-profile107-gitbugs-v3-q4km"
```

[FAIT] Cet installateur vérifie les empreintes et la présence effective de
l'adaptateur dans le manifeste, crée le tag distinct, puis effectue un test
technique manuel hors corpus. La réponse du test est archivée avant validation.
L'échec du test laisse le profil désactivé ; aucun essai caché ni réparation.
Le reçu d'activation est écrit uniquement après réussite. Un tag existant
n'est pas écrasé. L'API lit ensuite ce reçu pour 1.07 ; un redémarrage du
serveur avec le code modifié peut être nécessaire.

## Vérification et limites

[FAIT] 31 tests passent sur le nouveau branchement et les régressions des
profils, révisions et localisation. Les tests utilisent un client simulé,
explicitement identifié ; ils ne sont pas des résultats d'inférence Ollama.

[FAIT] La conformité HF du run est 49/64, contre 56/64 pour la base ; les
références exactement sélectionnées sont 25/64 contre 1/64. Le test est
uniquement positif, avec document lié inclus par construction. Abstention,
recherche exhaustive et pertinence d'incidents de production restent non
validées. La fusion bf16 puis Q4_K_M n'est pas équivalente à HF NF4.
[INTERPRÉTATION] Cette intégration convient à un essai de prototype avec revue
humaine ; elle ne démontre pas une amélioration générale ni une expertise.

Documentation officielle utilisée :
[import GGUF Ollama](https://docs.ollama.com/import),
[fusion des poids LoRA PEFT](https://huggingface.co/docs/peft/v0.21.0/package_reference/lora).

## État après installation locale — 12 octobre 2026

[FAIT] La conversion Kaggle version 3 est terminée. Le GGUF complet de
2 497 278 816 octets a été vérifié avec SHA256
`6416a8b17de616dc9eeff9b2716dfe551fa84039020340de82fbd7fa6d69475c`.
Le manifeste confirme les deux empreintes de l'adaptateur train GitBugs.

[FAIT] Ubuntu est accessible en dehors du bac à sable. Ollama 0.40.3
répond. Le tag 1.07 est réellement importé, avec digest
`ec86ff38b2712211247a96954c7088c9b782b39c56bfb85dda1e31145a8f8312`.
Le test manuel d'installation est passé : 109 tokens générés, arrêt naturel,
JSON conforme, référence existante, aucune autorisation d'exécution.
Le reçu `lab/local-profile-107/activation.json` est présent.

[FAIT] L'environnement `.venv-wsl` contient désormais Transformers 4.56.2
et son tokenizer. Un contrôle sans modèle a validé le gabarit local.
Le serveur de présentation a été lancé et répond HTTP 200 sur le port 8005.
Le matériel détecté est NVIDIA GeForce RTX 3050 Laptop GPU, 4 096 MiB.

[FAIT] Le test du branchement applicatif réel `review_v21.propose` est
passé : le tag fine-tuné 1.07 a été appelé, 98 tokens ont été générés avec
arrêt naturel, sans rejet et sans abstention. L'état final est
`review_required`. La réponse brute est conservée dans
`lab/local-profile-107/application-smoke-20261012T185907121190Z.json`.

[INCONNU] Ces contrôles techniques ne mesurent pas la précision du profil
sur des incidents de production. Statut : prototype avec revue humaine.
