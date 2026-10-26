# Usage et publication des données

## Périmètre actuel

Le projet utilise un espace local et des notebooks Kaggle privés. Aucune
autorisation de publication des corpus, extraits de code ou adaptateurs n'est
déduite des demandes d'entraînement. Le transfert vers Kaggle reste un
traitement par un service tiers, même lorsque le notebook est privé.

## Provenance et licences identifiées

- RCAEval RE2-SS : notices MIT des auteurs conservées avec révision et hashes.
  Les labels proviennent de pannes injectées ; les explications sont distinctes.
- Chart-1 et Chart-2 : notices JFreeChart LGPL-2.1-or-later, licence et copyrights
  sauvegardés dans datasets/defects4j-annotation-drafts-v1/chart-license-privacy.
- Defects4J : licence de l'outil distincte des licences des projets et des
  dépendances ; chaque projet doit être inspecté séparément.
- Les autres sources restent hors du corpus approuvé tant que leur périmètre
  d'utilisation et leurs annotations ne sont pas vérifiés.

## Mesures réalisées

Les sources brutes sont conservées ; chaque extrait possède une provenance.
Les notices Chart sont sauvegardées séparément plutôt qu'oubliées lors de
la sélection d'extraits. Aucun secret n'est détecté par le screening ciblé des
entrées Chart-1/Chart-2. Cette recherche ne garantit pas une absence exhaustive
de données personnelles ou de secrets dans tous les fichiers du projet.

## Questions restantes

L'identification d'une licence ne vaut pas conclusion juridique sur les
conditions du fine-tuning ou de la distribution d'un adaptateur. Documenter
les conditions applicables aux extraits et à leur éventuelle redistribution.
La réutilisation privée prévue ne transforme pas automatiquement ces questions
en permissions de publication.

Avant publication : établir la liste exacte des fichiers et modèles distribués,
vérifier les notices et obligations pour ce périmètre, contrôler les informations
sensibles et obtenir une autorisation de publication distincte. Aucune étape de
publication n'est exécutée par ce document.

## Admission actuelle

Chart-1 et Chart-2 : réponses approuvées par Chamseddine Doula, contrôle technique
réussi, licence identifiée et screening ciblé effectué. L'admission au corpus
reste pending tant que la revue d'utilisation et de confidentialité n'est pas
finalisée. Les autres réponses restent des brouillons, sans reviewer fictif.
