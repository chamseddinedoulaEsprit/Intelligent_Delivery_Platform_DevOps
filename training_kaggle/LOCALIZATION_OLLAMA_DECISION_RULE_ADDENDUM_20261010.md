# Addendum de portée — règle de décision Ollama (2026-10-10)

Cet addendum complète la règle pré-enregistrée
`LOCALIZATION_OLLAMA_DECISION_RULE_20261010.md`. Il ne la remplace pas et ne
change aucun seuil, critère de succès ni règle d’arrêt.

## Taille réelle et allocation

Le plan de validation `defects4j-review-v1/validation-execution-v1.jsonl`
contient 24 bugs, huit par projet : Chart, JxPath et Mockito. L’export figé
`defects4j-validation-evidence-v1/validation-inputs.jsonl` ne contient que
18 entrées : Chart-1..8, JxPath-1..8 et Mockito-2, Mockito-7. Le jeu de mesure
actuellement disponible est donc **18 dossiers dans 3 projets**, pas 46.
Il ne permet pas une conclusion précise sur la généralisation aux projets ;
les intervalles bootstrap par projet avec seulement trois groupes seront
instables et doivent être présentés comme tels.

## Six dossiers absents et statut de reproduction

La différence de listes identifie Mockito-1, Mockito-3, Mockito-4, Mockito-5,
Mockito-6 et Mockito-8 comme absents de l’export figé.

Au moment de la création de l’export, son `inventory.json` attribuait aux six
statuts agrégés : quatre `timeout`, un `not_reproduced` et un
`pending_execution`. Il ne conserve pas dans ce résumé l’association complète
statut ↔ identifiant ; il serait donc incorrect de prétendre que le détail
historique par dossier est établi à partir de ce seul fichier.

L’inspection ultérieure des métadonnées du run
`defects4j-reproduction-v3` donne pour les mêmes dossiers :

| Dossier | Statut dans la reproduction v3 | Conséquence pour l’export figé |
|---|---|---|
| Mockito-1 | timeout | absent |
| Mockito-3 | timeout | absent |
| Mockito-4 | timeout | absent |
| Mockito-5 | not_reproduced | absent |
| Mockito-6 | timeout | absent |
| Mockito-8 | reproduced | absent de l’ancien export, bien qu’une reproduction ultérieure existe |

La différence entre l’ancien total agrégé et les statuts v3 s’explique par la
chronologie : Mockito-8 était encore `pending_execution` au gel de l’export,
puis a été reproduit dans v3. La cause opérationnelle des quatre timeouts
(checkout, compilation ou tests) n’est pas attribuée ici sans analyser leurs
journaux respectifs. Le statut `not_reproduced` ne prouve pas une cause
spécifique.

## Régénération possible et limites

- Une nouvelle version de validation peut être construite à partir des
  artefacts v3 déjà disponibles, en ajoutant au minimum Mockito-8 après audit
  de ses candidats et de ses preuves.
- Les cinq autres dossiers ne doivent pas être convertis de force en cas
  positifs. Une reproduction bornée supplémentaire peut être tentée à partir
  de la même révision Defects4J et de l’environnement isolé ; les timeouts
  peuvent persister. Les traces enregistrées en amont pourraient soutenir un
  protocole distinct, mais elles ne doivent pas être mélangées silencieusement
  aux traces reproduites localement.
- Toute régénération doit créer un nouveau dossier versionné avec nouvelles
  empreintes. Le jeu actuel reste immuable et les dossiers de test restent
  exclus.
- Même en ajoutant Mockito-8, le total serait au plus 19/24 et toujours limité
  à trois projets. Cela ne satisfait pas la demande de 46 exemples et ne donne
  pas une base solide pour une conclusion d’assistance encadrée selon la règle
  gelée.

La route n’a pas été appelée : Ollama ne répond pas. Aucune génération ni
mesure n’a été faite.
