# Vérification des sources officielles et corrections

Sources consultées le 9 octobre 2026 :

- https://github.com/jfree/jfreechart : LGPL version 2.1 ou ultérieure.
- https://www.gnu.org/licenses/gpl-faq.en.html : usages internes et distinction
  entre modifications privées et distribution ; ne répond pas spécifiquement
  au statut d'un adaptateur de modèle entraîné.
- https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html : texte de la licence,
  également conservé depuis les worktrees officiels.
- https://www.kaggle.com/terms : les soumissions, y compris à audience limitée,
  impliquent des droits accordés au service ; notebook privé ne signifie pas
  traitement exclusivement local.

## Corrections appliquées ou nécessaires

1. Ne pas qualifier les fichiers JFreeChart de MIT parce que l'outil Defects4J
   a une licence distincte. Notices identifiées : LGPL-2.1-or-later.
2. Conserver les notices, copyrights, fichiers source de provenance et texte
   de licence avec les extraits. Une sélection d'extrait sans sa notice doit
   être accompagnée de cette notice dans le paquet de provenance.
3. L'absence de tokens détectés est un résultat de screening ciblé, pas une
   certification générale d'absence de données personnelles.
4. Les contrôles effectués par l'assistant portent la provenance assistant.
   Chamseddine Doula est enregistré uniquement pour les deux réponses qu'il
   a explicitement approuvées. Aucun reviewer simulé n'est créé.
5. Les candidats sont des pistes d'investigation. La correspondance avec un
   fichier modifié mesure la localisation du patch, pas une cause unique.
6. Les approbations des réponses Chart-1/Chart-2 sont conservées, sans étendre
   leur portée aux licences, aux autres cas ou à une autorisation de publication.

## Résultat de la recherche

Les sources permettent d'identifier les licences et de préparer une conservation
correcte des notices. Elles ne fournissent pas une garantie juridique générale
sur l'entraînement et la redistribution d'adaptateurs à partir de ce corpus.
Cette incertitude n'empêche pas la reproduction locale et la revue des preuves,
qui continuent. Aucun faux statut d'approbation n'est ajouté pour la masquer.
