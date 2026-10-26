# Correction de l'export 1.07 — 12 octobre 2026

[FAIT] La version 1 du kernel `chamsdl/idp-profile107-gitbugs-gguf`
a échoué à l'import de `AutoModelForCausalLM` avec
`cannot import name 'GenerationMixin' from 'transformers.generation'`.
La fusion et la quantification de l'adaptateur n'ont pas abouti.

[FAIT] Les diagnostics récupérés montrent deux remplacements de Transformers
dans la session : 5.16.1 vers 4.57.6, puis vers 4.56.2. Les installations
ont réussi, mais le notebook n'a pas démarré un nouvel interpréteur avant
l'import de fusion. Le resolver signale aussi des conflits avec diffusers
préinstallé. Ces diagnostics sont conservés, avec leurs SHA256, dans
`results/profile107-gguf-attempt1-20261012/`.

[INTERPRÉTATION] Des modules déjà chargés après remplacement des packages
constituent une cause plausible du conflit. Le traceback ne permet pas
d'isoler à lui seul toutes les causes possibles.

[FAIT] La version 2 utilise un environnement `venv` sans héritage des
packages du notebook. PyTorch CPU 2.11.0 y est installé séparément. La fusion
utilise Transformers 4.56.2 et PEFT 0.17.1 ; un processus neuf teste
`GenerationMixin`, `AutoModelForCausalLM`, `AutoTokenizer`, `Qwen3ForCausalLM`
et `PeftModel` avant tout téléchargement de poids.

[FAIT] Le script de fusion est ensuite exécuté dans un autre processus
isolé (`python -I`). Une fois celui-ci terminé, le convertisseur utilise
Transformers 4.57.6, version déclarée par le commit llama.cpp épinglé.
Le convertisseur est testé par `--help` avant utilisation ; ses journaux et
ceux de la fusion restent archivés. Aucun import Transformers/PEFT du
processus Jupyter n'est utilisé pour ces opérations.

[FAIT] La révision de base, les deux SHA256 de l'adaptateur, le commit
llama.cpp, la fusion bf16 CPU et la quantification Q4_K_M sont inchangés.
Il ne s'agit pas d'un nouvel entraînement. Les contrôles d'empreintes et
le refus d'un export incomplet restent obligatoires.

[FAIT] Le test `test_profile107_export.py` passe : compilation de toutes les
cellules et du script produit, appel du processus isolé, absence d'héritage
des packages et conservation des empreintes de base/adaptateur. Ce test ne
charge pas de modèle et ne démontre pas que l'environnement Kaggle a terminé.

[FAIT] La version 2 est soumise ; `SUBMISSION.json`, `PREPARATION.json`
et `STATUS.json` sont conservés dans
`submission-profile107-gguf-v2-isolated-20261012/`.
[INCONNU] Résultat final de la conversion à ce stade.

[FAIT] Le profil 1.07 dans l'application reste désactivé jusqu'à un import
Ollama vérifié et un contrôle local réussi. Statut : prototype.

## Addendum — échec de création du venv, version 2

[FAIT] La version 2 s'arrête avant l'installation des bibliothèques et le
téléchargement des poids. `create_venv.stdout.txt` indique que l'appel à
`python3 -m ensurepip --upgrade --default-pip` retourne le code 1.
Son stderr est vide ; une absence du paquet système `python3-venv` n'est
donc pas établie. Les diagnostics sont conservés sous
`results/profile107-gguf-attempt2-20261012/`, sans écraser la tentative 1.

[FAIT] La version 3 crée l'environnement avec `venv --without-pip` et utilise
le pip du processus hôte avec `--python <environnement>` pour y installer
les dépendances. Les imports et opérations de fusion/conversion restent
dans les interpréteurs isolés. Cette méthode est documentée pour un venv
sans pip dans la [documentation officielle de pip](https://pip.pypa.io/en/stable/topics/python-option/).

[FAIT] Deux tests locaux passent, dont la création réelle d'un environnement
sans pip puis sa gestion par `pip --python`, sans réseau ni poids de modèle.
Les empreintes de base et d'adaptateur sont identiques à la version 1.
La version 3 a été soumise ; son reçu et son état sont dans
`submission-profile107-gguf-v3-20261012/`.
[INCONNU] Réussite finale de la conversion sur Kaggle à ce stade.
