# Addendum n°2 — sélection déterministe et décision sur la cohorte de 24 cas

Date : 2026-10-10 (Africa/Tunis). Cet addendum complète le protocole de
construction `LOCALIZATION_24_INPUT_CONSTRUCTION_PROTOCOL_20261010.md` sans
modifier les protocoles one-shot antérieurs. Il est écrit avant la construction
des entrées finales. L'utilisateur valide le seuil minimal de 12 cas évaluables.

## Sélection déterministe des candidats

Les candidats sont des chemins distincts de fichiers SOURCE de production
uniquement : fichiers `.java` sous `src/main/java` du checkout buggy exact de
chaque cas. Les sources de test, fichiers générés et artefacts compilés ne sont
jamais des candidats. Les fichiers et noms de tests échoués peuvent être
présentés comme éléments de preuve, mais jamais comme candidats.

Le pool initial est l'union dédupliquée des sources de production nommées par
les cadres de la trace locale et des sources de production trouvées par la règle
test-vers-source ci-dessous. BM25 n'est utilisé ni pour découvrir, filtrer,
sélectionner, ni ordonner les candidats. Aucun patch, diff, fichier touché,
référence, annotation ou résultat de modèle n'est lu.

Pour les cas sans source exploitable dans la trace, pour chaque nom de test
échoué :

1. Résoudre sa classe de test à partir de son nom pleinement qualifié, puis
   établir son package depuis la déclaration de package du fichier de test.
2. Normaliser le nom de classe de test en minuscules alphanumériques; retirer
   un préfixe `Test` et un suffixe parmi `TestCase`, `Tests`, `Test` si présents.
   Normaliser de la même manière le nom de base de chaque fichier source de
   production. Calculer la similarité Jaccard des ensembles de segments
   alphanumériques de ces noms. Le score de nom est 1 pour égalité normalisée
   exacte, sinon ce Jaccard. Les méthodes de test n'affectent pas ce score.
3. Calculer la distance de package comme le nombre de segments de répertoire
   différents entre le package du test et celui de la source, après retrait de
   leur plus long préfixe commun. Un package identique a distance 0.
4. Ordonner les candidats de test-source par score de nom décroissant, distance
   de package croissante, puis chemin source normalisé lexicographique croissant.

L'ordre de sélection final avant mélange est : sources de production citées
dans la trace selon l'ordre des cadres de pile; puis les sources test-vers-source
selon l'ordre de classement défini ci-dessus. Dédupliquer par chemin normalisé.
Si des places restent parmi les sept, ajouter les sources de production du même
package que les classes de production nommées dans la trace ou les tests, en
ordonnant par distance de package croissante, score Jaccard de nom décroissant,
puis chemin normalisé lexicographique croissant. Garder les sept premières au
maximum. Enregistrer les rangs pré-mélange et les critères dans les métadonnées
de construction, jamais dans l'entrée visible du modèle; mélanger ensuite avec
la graine `20261010` déjà fixée.

Un identifiant de test dont le fichier source ne peut pas être résolu dans le
checkout buggy exact n'autorise pas à deviner un nom de candidat. Signaler la
source manquante; conserver le cas, avec le pool disponible, et appliquer le
critère d'évaluabilité après gel et ouverture des références. Ne pas substituer
le worktree d'un autre bug ou d'une autre révision.

BM25 n'est pas utilisé dans cette campagne pour la génération ou la sélection
des candidats. S'il est ultérieurement calculé comme classement sur le pool
figé, le rapport le qualifiera de baseline BM25 sur pool partagé et non de
source indépendante de candidats; aucune baseline BM25 indépendante ne sera
revendiquée.

## Seuil d'évaluabilité et application de la règle gelée

Un cas est évaluable pour décider uniquement si les trois conditions sont
réunies : (a) au moins un fichier de cible faible est présent dans le pool,
(b) le pool contient au moins trois chemins distincts de fichiers source de
production, et (c) le prompt B complet fait au plus 4096 tokens. Les autres cas
restent dans le dénominateur des 24 et sont rapportés séparément par motif; ils
ne sont jamais supprimés ou remplacés.

Il faut au moins 12 cas évaluables sur 24 pour appliquer une décision. En
dessous de ce seuil, la conclusion obligatoire est « non concluant », sans
reclassement de cas ni changement de seuil après observation.

À partir de 12 cas évaluables, appliquer sans modification la règle de décision
déjà gelée dans `LOCALIZATION_RANKING_ONE_SHOT_ADDENDUM_20261010.md` : ne retenir
une valeur de classement que si Qwen base/B dépasse à la fois le premier
candidat mélangé et la baseline aléatoire en Top-1 et MRR, avec les intervalles
bootstrap appariés par cas à 95 % entièrement du côté positif pour les quatre
différences. Sinon, conclure « aucune valeur de classement démontrée ». Les
cas évaluables seulement entrent dans ces comparaisons; les dénominateurs et
motifs d'exclusion des métriques de classement sont fournis à côté.

Rapporter les résultats par projet ainsi que les résultats agrégés des seuls
cas évaluables. Le bootstrap par cas ignore la corrélation intra-projet et peut
donner des intervalles optimistes; le signaler explicitement. Avec huit cas
prévus par projet, les résultats par projet restent descriptifs et ne remplacent
pas l'analyse agrégée. Une contamination de Defects4J dans le pré-entraînement
de Qwen reste possible. Le pool majoritairement issu du même paquet peut rendre
la tâche plus facile et moins représentative d'un incident CI réel.

## État de ce gel

Cet addendum autorise la préparation des entrées seulement. Les 24 cas restent
la cohorte d'évaluation unique de l'option B, pas un jeu de confirmation pour une
autre campagne. Aucune génération, évaluation de modèle ou ouverture de référence
n'est autorisée par cet addendum.
