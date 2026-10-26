# Suite après l’arrêt de précontrôle — holdout neuf, 2026-10-10

## Réservation et file préparée

La réservation `datasets/defects4j-new-holdout-reservation-v1/reservation.json`
contient 24 identifiants distincts : huit Compress, huit Jsoup et huit Time.
Ils sont marqués `new_test`, `labels_inspected=false`,
`model_evaluated=false` et `must_not_train=true`.

`prepare_new_holdout_reproduction_queue.py` a produit
`datasets/defects4j-new-holdout-reproduction-v1/reproduction_queue.jsonl` à
partir de ces identifiants et des `trigger_tests` de Defects4J à la révision
`8c16da8230843cdc918eaf4ddb449637f02b83c6`. La file ne contient que
l’identifiant, le projet, les tests déclencheurs, la révision et les empreintes
des `trigger_tests`; elle ne contient ni patch ni cible. SHA256 de la file :
`349e8d9d1758b6c27a3ca1bd25baa5dfeb0a0c1eb6d469ba53eaa4dc19bd1a78`.
Le manifeste enregistre zéro chevauchement avec les 18 identifiants de validation.

## Blocage d’exécution

La reproduction n’a pas commencé. `reproduce_defects4j.py` exige POSIX/WSL et
le JDK 11 Linux isolé. L’appel WSL normal a renvoyé `E_ACCESSDENIED`. Après
demande d’accès élargi, WSL a encore échoué avant d’exécuter le shell :
`getpwuid(0) failed`, montage de `C:\` impossible et `/bin/sh` introuvable.
Il n’y a donc aucun statut de reproduction ou trace locale pour ces 24 cas.

## Suite nécessaire

Rétablir une distribution WSL opérationnelle ou fournir un runner Linux, puis
lancer la file dans un nouveau dossier de reproduction. Après reproduction,
construire les entrées sans consulter les patches, mesurer tous les prompts
avec le tokenizer figé et résoudre toute entrée trop longue avant de geler le
nouveau protocole. Aucun fine-tuning ou run Kaggle n’est lancé à cette étape.
