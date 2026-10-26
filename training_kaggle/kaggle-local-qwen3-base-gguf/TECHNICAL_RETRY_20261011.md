# Correction technique — smoke test llama.cpp

Le premier lancement a converti et quantifié la base, puis le smoke test a
échoué avec `error: invalid argument: -no-cnv`. Cette option n'est pas reconnue
par `llama-cli` au commit llama.cpp épinglé.

Correction limitée : suppression de `-no-cnv` dans la commande du smoke test.
Le test continue à charger le même GGUF et à générer 48 tokens au plus avec
`--temp 0`. La révision HF, le commit llama.cpp, le type BF16 de conversion,
Q4_K_M, le prompt de test et toute configuration de localisation restent
identiques. Aucun adaptateur n'est ajouté. Aucun résultat de conversion réussi
n'est affirmé avant la fin du rerun.

Après le statut `ERROR` de la version 2, le traceback détaillé n'était pas
récupérable via Kaggle CLI. La version 3 conserve les mêmes révisions et
paramètres, mais capture stdout/stderr à chaque sous-étape (fetch, pip, CMake,
conversion, quantification, smoke test) et place le clone llama.cpp sous `/tmp`
pour éviter de le publier comme sortie. Cette instrumentation vise à rendre
visible toute prochaine erreur, sans prétendre en connaître la cause actuelle.

Les journaux archivés de la version 3 montrent que la compilation CMake, la
conversion HF-vers-GGUF et la quantification Q4_K_M se sont terminées. Le
smoke test atteint `Loading model...`, mais les fichiers archivés ne donnent pas
son code de sortie ; aucune cause plus précise n'est établie. La version 4
borne donc le contexte du smoke test à 4096 et réduit sa génération de contrôle
de 48 à 8 tokens ; elle écrit aussi chaque code de sortie (y compris timeout)
dans les diagnostics. La base, les révisions, le type de conversion et la
quantification ne changent pas. Il s'agit uniquement du smoke test technique,
pas d'une évaluation du modèle.

## Version 5 — correction disque (2026-10-12)

Le traceback v4 confirme un manque d'espace pendant l'écriture de l'archive ZIP, après la génération du GGUF. Correction strictement technique : suppression de l'étape ZIP ; les artefacts sont conservés directement dans le dossier publié par Kaggle. Le téléchargement se fait fichier par fichier depuis l'onglet Output. Les snapshots HF et GGUF BF16 restent temporaires sous `/tmp` et sont supprimés dès que le Q4_K_M est vérifié.

Le modèle, la révision HF, le commit llama.cpp, le type BF16, la quantification Q4_K_M, ainsi que le smoke test borné (contexte 4096, 8 tokens, température 0) ne changent pas. La v5 doit encore terminer avec succès avant que la base soit considérée exportée.
