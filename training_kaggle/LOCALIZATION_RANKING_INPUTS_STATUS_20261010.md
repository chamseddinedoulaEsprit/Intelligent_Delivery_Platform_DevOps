# État des entrées du benchmark de classement — 10 octobre 2026

## Entrées figées

Le jeu d'entrées est dans `datasets/localization-ranking-test-v3/test-inputs.jsonl`.
Il contient les 18 reproductions disponibles du test Defects4J : Compress (8),
Jsoup (8) et Time (2). Les six cas Time en timeout restent exclus et ne sont
pas remplacés par des cas d'une autre partition.

Le SHA256 de `test-inputs.jsonl` est
`690be1f903024325e2376632bc0e6f80d244e896f8b22ac3d64ecb755febad3f`.
`retrieval-audit.json` conserve le hash de la source, les tailles de candidats,
les distracteurs ajoutés et les paramètres de retrieval. Le contrôle a trouvé
zéro champ oracle interdit dans les entrées, zéro cas sous le minimum de trois
chemins distincts et trois projets représentés. Distribution : 7 cas à 3
chemins, 4 à 4, 4 à 5, 2 à 6 et 1 à 7.

Les candidats ajoutés proviennent d'un BM25 reproductible appliqué aux sources
Java de la révision buggy locale, avec le test en échec et le texte de trace
comme requête. Deux fichiers supplémentaires sont ajoutés par cas, sauf si le
jeu initial en comporte moins d'un chemin distinct, auquel cas le nombre est
augmenté pour atteindre trois chemins. Ils sont qualifiés de *distracteurs de
récupération*; leur difficulté sémantique et leur caractère négatif causal
n'ont pas été revus par un humain.

Le constructeur `build_localization_ranking_inputs.py` ne lit que le JSONL des
entrées gelées et les worktrees buggy. Il n'ouvre ni `review_packets.jsonl`, ni
les patches, ni les réponses attendues. Les références demeurent hors du
dossier d'entrée. Les anciens dossiers préparatoires v1 et v2 sont conservés;
v3 est la version sans métadonnée de construction exposée au modèle.

## Contrôles et limites restantes

- Les checks Python de syntaxe sont passés pour le constructeur et les
  évaluateurs touchés.
- Les six tests ciblés de localisation et de garde-fou passent.
- Aucun modèle n'a été appelé, aucune sortie brute n'a été produite et aucun
  score de classement n'a été calculé.
- Le test « la cible faible du patch n'est pas toujours classée première » ne
  peut être établi sans comparer aux références après gel; il reste donc
  explicitement en attente. Si toutes les cibles disponibles sont premières,
  le jeu ne permet pas d'évaluer le classement et ne doit pas être filtré ou
  réordonné après coup.
- Les références de patch mesurent seulement un chevauchement faible. Le rappel
  de cible, la pertinence des citations et la causalité sont des contrôles
  distincts; seuls les deux premiers peuvent être partiellement examinés par
  comparaison aux fichiers touchés, tandis que la causalité exige une revue
  sémantique humaine.
- Ce pilote reste limité à 18 incidents et trois projets. Les six timeouts
  réduisent la population; aucun résultat ne justifie une généralisation large.

Prochaine étape autorisée : exécuter une campagne figée sur ces entrées avec la
base Qwen et la consigne B décidées, archiver chaque réponse brute et sa décision
de garde-fou, puis seulement après gel des sorties ouvrir le coffre des
références pour calculer les métriques préenregistrées. La revue des 20
citations et la ligne additionnelle Chart-1 restent des tâches humaines; aucun
jugement n'est rempli automatiquement.

## Décision maintenue

La base avec B reste la référence expérimentale. L'adaptateur est abandonné pour
l'instant, la route de production reste désactivée et le statut reste
**prototype**.
