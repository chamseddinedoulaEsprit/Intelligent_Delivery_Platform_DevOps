# Invalid JSON et revue des citations HF — 10 octobre 2026

Analyse des sorties déjà archivées de la condition B. Aucune génération n'a été relancée. Le journal v7 fixe `max_new_tokens=256`. Il n'enregistre toutefois ni le nombre de tokens générés ni le motif d'arrêt par ligne; le nombre exact de tokens de complétion n'est donc pas récupérable à partir de ces sorties. Les longueurs de caractères ci-dessous sont mesurées dans les chaînes brutes. Les fins au milieu d'une chaîne et les parse errors sont compatibles avec l'atteinte de la limite, mais cela ne prouve pas que chacune ait produit exactement 256 tokens. Les prompts étaient sous la limite 2048 et n'ont pas été tronqués.

| Modèle / dossier | Tokens du prompt | Limite de nouveaux tokens | Taille brute | Erreur de parsing | Fin observée |
|---|---:|---:|---:|---|---|
| Base / Chart-4 | 1900 | 256 | 955 caractères | `JSONDecodeError: Expecting property name enclosed in double quotes`, ligne 13, colonne 2, caractère 955 | Objet interrompu après une virgule et des espaces |
| Adaptateur / Chart-1 | 1867 | 256 | 1013 caractères | `JSONDecodeError: Unterminated string`, ligne 1, colonne 284, caractère 283 | Explication interrompue au milieu de la phrase `... applied to the method` |
| Adaptateur / Chart-3 | 1859 | 256 | 964 caractères | `JSONDecodeError: Unterminated string`, ligne 1, colonne 958, caractère 957 | Sortie interrompue pendant la clé `authorizes_execution` (`\"author`) |

Conclusion technique : les trois réponses ont été rejetées parce qu'elles ne formaient pas du JSON analysable; le symptôme ressemble à une complétion coupée, et les prompts eux-mêmes ne sont pas au plafond. Il manque le comptage token et le motif d'arrêt pour attribuer avec certitude chaque troncature à `max_new_tokens`. L'évaluateur source a été modifié pour enregistrer à l'avenir `generated_tokens`, `max_new_tokens`, `reached_new_token_limit` et `ended_with_eos`. Ce changement n'altère pas les fichiers de résultats v7 et n'a pas été exécuté sur le modèle.

## Revue humaine à faire

Le gabarit original de 20 lignes reste intact et en attente. Une copie de travail
de 21 lignes (20 originales + le cas Chart-1) est dans
`results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/diagnostic/human-review-working-copy-21.jsonl`.
Le cas Chart-1, base/B, est aussi conservé seul dans
`results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/diagnostic/chart1-first-ranked-file-human-review.jsonl`.

La question à trancher humainement est : **la preuve `code-05461eb5f2323a6c-106` soutient-elle le premier fichier choisi, `LegendItemCollection.java` ?** Le premier fichier diffère de la cible faible du patch, qui apparaît deuxième. L'extrait cité montre `getItemCount()` retournant `items.size()` et la méthode `iterator()`. Le contexte du test indique une assertion `expected 1, got 0`, avec le récepteur déclaré `LegendItemCollection`. La revue doit juger séparément si l'identifiant existe, si l'extrait soutient le premier choix au regard du test, et s'il établit une causalité; les deux dernières questions ne se déduisent pas du simple chevauchement avec le patch. Les champs de jugement humain, du relecteur et des notes sont laissés vides.

## Décision maintenue

La base avec B reste uniquement une référence expérimentale; l'adaptateur est abandonné pour l'instant, la route demeure désactivée, et le statut reste prototype. Cette revue n'autorise ni activation ni nouvelle phase d'entraînement.
