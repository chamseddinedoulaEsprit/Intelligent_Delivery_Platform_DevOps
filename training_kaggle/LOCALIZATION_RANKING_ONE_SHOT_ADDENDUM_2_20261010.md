# Addendum n°2 — garde-fous d’analyse avant l’évaluation one-shot (2026-10-10)

Cet addendum complète, sans remplacer ni modifier, le préenregistrement et
l’addendum n°1 `LOCALIZATION_RANKING_ONE_SHOT_ADDENDUM_20261010.md`. La seule
configuration d’inférence demeure la base Qwen avec consigne B, graine 42,
`temperature=0` et `max_new_tokens=512`, sur les 18 entrées gelées
Compress/Jsoup/Time. L’adaptateur n’est pas évalué.

## Règles additionnelles fixées avant la génération

1. Après archivage et empreinte des 18 sorties, les références seront ouvertes.
   Pour chaque incident, compter les fichiers de la cible faible absents de la
   liste des candidats. Ces incidents seront étiquetés **non évaluables pour le
   classement**, rapportés séparément des échecs du modèle. Ils restent dans la
   cohorte des 18 et ne sont ni supprimés ni remplacés. Le rapport donnera le
   dénominateur de cohorte, le nombre évaluable et le nombre non évaluable.
2. Avant tout calcul de métrique, auditer l’association entre cible faible et
   position, chemin, nom de fichier et longueur des extraits visibles. Tout
   signal ou déséquilibre détecté sera rapporté comme limite. Aucun cas ne sera
   retiré, réordonné ou repondéré à la suite de cet audit.
3. Le bootstrap par cas ignore la corrélation intra-projet; ses intervalles
   peuvent donc être optimistes. Présenter aussi les résultats descriptifs par
   projet. Avec seulement deux cas, Time ne permet aucune conclusion propre au
   projet.
4. Defects4J est un corpus public ancien. Une contamination de ses contenus ou
   de cas proches dans le pré-entraînement de Qwen est possible et ne peut pas
   être exclue ici.
5. Le runner de cette campagne doit journaliser, pour chacun des 18 cas, le
   nombre exact de tokens de complétion, les IDs générés, le texte brut et un
   motif d’arrêt explicite (`eos`, `max_new_tokens` ou autre critère d’arrêt),
   ainsi que la décision et les raisons du garde-fou. Il doit distinguer
   `rejected_by_guard` de `model_abstained`. Aucun parse ou texte n’est réparé.
   Si le runner ne produit pas ces champs, il est corrigé et vérifié avant toute
   génération.
6. Le jeu historique de 18 entrées « Chart 8 / JxPath 8 / Mockito 2 » provient
   de l’export de validation
   `datasets/defects4j-validation-evidence-v1/validation-inputs.jsonl` :
   Chart-1..8, JxPath-1..8, Mockito-2 et Mockito-7. L’évaluation HF v7 n’en a
   utilisé qu’un sous-ensemble de huit. Le jeu test gelé ici contient
   Compress-1..8, Jsoup-1..8, Time-3 et Time-4. La comparaison mécanique des
   identifiants confirme zéro cas commun entre ces deux fichiers; le jeu
   historique ne sera pas réutilisé comme test.

## Portée et séquence

L’ordre de traitement et les 18 entrées ne changent pas. Les références ne sont
pas fournies au runner. Elles ne seront lues qu’après gel et empreinte des
sorties. L’audit structurel ci-dessus précède le scoring. Une cible absente des
candidats demeure dans la cohorte et est indiquée comme non évaluable pour le
classement; elle n’est pas imputée à une erreur de génération/localisation.
Les sorties rejetées sur les autres cas restent des échecs de classement selon
la règle déjà figée.

Ce petit test n’autorise pas une affirmation causale ni une généralisation à
Time. La contamination possible de pré-entraînement est une limite. Toute
modification future de consigne, modèle, paramètres, ordre ou candidats rendra
cette partition déjà consultée impropre à une nouvelle évaluation confirmatoire.

## Empreintes et état

SHA256 de ce fichier : consigné séparément dans
`LOCALIZATION_RANKING_ONE_SHOT_ADDENDUM_2_HASHES_20261010.json`. Le hash du
premier addendum, du jeu d’entrées et du préenregistrement original y sont
également consignés pour vérifier qu’ils n’ont pas été remplacés.

Cet addendum ne contient aucun résultat du jeu test. Il est daté avant la
génération one-shot.
