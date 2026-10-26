# Guide d’annotation — jeu de référence Sprint 2

1. Exécuter `python artifacts/gold-set/make_annotation_sheet.py` après la collecte.
2. Ouvrir `annotations.csv` et le fichier `candidates/<nom>.numbered.txt` correspondant.
3. `decisive_line` : numéro de la **première ligne qui énonce l’erreur réelle**.
4. Ne pas choisir un résumé, un nombre d’échecs ou `exit code 1` si une erreur précise existe avant.
5. Si la ligne décisive est incertaine, laisser `decisive_line` vide ; aucune annotation n’est inventée.
6. `cause_category` : choisir uniquement `test_failure`, `dependency`, `build`, `infra_network`, `timeout`, `config`, `lint` ou `other`.
7. Une catégorie reste vide si la preuve ne permet pas de trancher.
8. `similar_incident` : nom exact d’un **autre** fichier `.log` de `manifest.json`, déjà terminé avant ce run, si l’équivalence est vérifiée ; sinon laisser vide.
9. `annotator` : identité ou pseudonyme de la personne qui a vérifié la ligne.
10. Conserver `file`, `run` et `job` inchangés ; conserver les logs bruts.
11. `make_annotation_sheet.py` préserve les quatre colonnes d’annotation déjà remplies lors d’une nouvelle collecte.
12. Exécuter `python artifacts/gold-set/measure.py` seulement après annotation ; sans ligne décisive, la mesure est refusée.
13. Si moins de 10 lignes sont annotées, le rapport indiquera « résultats non significatifs ».
14. Le Recall@5 de 1.07 exige au moins 10 références `similar_incident` renseignées parmi les lignes annotées.

## Composition du jeu

Le jeu contient 14 logs mais seulement 8 types d'échec distincts : pydantic « no matching workflow run » ×4, black « CHANGES.md » ×2, requests « ruff format » ×2 et httpx « InvalidDistribution » ×2. Les doublons peuvent gonfler les scores : les résultats sont à lire comme une tendance, sans conclusion de performance généralisable.
