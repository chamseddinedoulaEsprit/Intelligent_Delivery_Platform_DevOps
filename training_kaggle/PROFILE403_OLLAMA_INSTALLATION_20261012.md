# Installation Ollama du profil 4.03 — 12 octobre 2026

[FAIT] L'utilisateur autorise l'installation Ollama du résultat NAB 4.03.
Les artefacts HF sont vérifiés par les manifestes SHA256. Le checkpoint
utilisé est `results/train/adapter`, jamais le smoke.

[FAIT] La conversion privée `chamsdl/idp-profile403-nab-gguf`, version 1,
est soumise et son statut mesuré est RUNNING. Le notebook compilé reprend
la chaîne isolée réussie de 1.07. La base est figée à
`cdbee75f17c01a7cc42f958dc650907174af0554`; les deux empreintes d'adaptateur
attendues et celle du notebook sont dans
`submission-profile403-gguf-v1-20261012/PREPARATION.json`.

[FAIT] Le chemin prévu est fusion bf16 CPU, conversion llama.cpp au commit
`a9d27ac693ff0a1d3cba449c912c2b891904a4c7`, puis Q4_K_M. Aucun entraînement.
Cette conversion est effectuée sur Kaggle CPU, l'inférence locale par Ollama.

[FAIT] Le pipeline attend la fin de la conversion, télécharge par blocs,
vérifie SHA256, puis importe dans Ubuntu sous le tag distinct
`idp-qwen3-anomaly-403:nab-v1-q4_k_m`. Il ne remplace aucun tag existant.
Le test manuel hors corpus reprend le système réellement entraîné et le
schéma à six champs. La sortie brute, les tokens et le motif d'arrêt sont
archivés. Aucune réparation de sortie ou relance de génération.

[INCONNU] Réussite de l'installation locale tant qu'aucun reçu d'installation
et de test conforme n'est présent dans `lab/local-profile-403/install-*/`.
Un test de format n'est pas une mesure de précision.

[FAIT] Le pipeline ne modifie ni n'active le branchement applicatif 4.03.
Installer un tag dans Ollama et l'utiliser dans l'application sont deux
opérations distinctes. 1.07 reste sur son tag déjà activé.

[INTERPRÉTATION] Les résultats HF 30/32 acceptés permettent un essai technique,
sans démontrer une détection d'anomalies opérationnelle ni une expertise.
Fusion bf16/Q4_K_M et HF NF4 ne sont pas équivalents. Statut : prototype.
