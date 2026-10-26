# Defects4J Reproduction & Evidence v1

## Environnement et installation

WSL Ubuntu, Java système 21, Git et Perl détectés. Bootstrap isolé :
`setup_defects4j.sh`, dépôt à la révision
8c16da8230843cdc918eaf4ddb449637f02b83c6 et JDK 11 Adoptium.
Le bootstrap conserve outils et archives dans local-tools/, ignoré par Git.
Aucun sudo ni remplacement du Java système. Si unzip manque, le paquet est
seulement téléchargé et extrait dans ce dossier, sans installation système.
Le script vérifie les modules Perl avant de déclarer l'environnement prêt.
L'initialisation officielle init.sh reste nécessaire pour les dépôts et outils
externes de Defects4J ; elle n'est pas encore exécutée.

## Protocole

`reproduce_defects4j.py` fonctionne dans WSL/Linux avec JAVA_HOME explicite.
Il reprend les 134 packets et leur partition figée. Chaque bug passe par
checkout buggy, compilation puis tests déclencheurs (`test -r`).
Délais : checkout 600 s, compilation 600 s, tests 300 s. À expiration,
le groupe de processus reçoit TERM puis KILL après cinq secondes.
Les reprises lisent les résultats complets ; un dossier incomplet est conservé
et exige un nouveau dossier de campagne.

## Artefacts et statuts

Chaque dossier artifacts/PROJET-ID conserve commandes JSON, stdout/stderr,
stack_trace.txt, candidates.json, metadata.json, sha256.json et worktree.
La campagne écrit reproduction_manifest.json, reproduction_packets.jsonl,
failures.jsonl. Les erreurs de checkout, compilation et tests sont conservées.
Les statuts utilisés sont reproduced, partial_reproduction, build_failed,
test_failed_differently, timeout et not_reproduced.

`reproduced` signifie que la commande de tests aboutit et que tous les tests
déclencheurs attendus apparaissent parmi les échecs enregistrés localement.
Ce critère ne prouve pas l'identité exacte des exceptions ni la causalité.
Une comparaison des signatures d'erreurs reste nécessaire à la revue.

## Preuves et candidats

Les traces officielles restent distinctes des traces locales. Les fichiers
locaux sont empreintés. Les candidats utilisent uniquement les frames de
stack trace et les fichiers de la version buggy : résolution classe/fichier,
exclusion des frames Java/JUnit/Ant et de répertoires test, puis ordre des frames.
Les extraits de code entourent la ligne observée. Aucun score probabiliste
n'est fabriqué ; confidence reste null. Cette baseline peut manquer un bug
qui n'apparaît pas directement dans la trace. Elle n'utilise pas de couverture.

## Évaluation et séparation

Les patches et target_metadata ne sont jamais lus par le générateur de
candidats. Les métriques futures Top-1/Top-3/MRR mesurent le recouvrement
avec les localisations du patch, séparément de la qualité de cause racine.
Le test figé ne doit pas servir à ajuster la sélection ou les prompts.
Aucune annotation n'est approuvée automatiquement et aucun E3 n'est lancé.

## État des résultats

Bootstrap en cours de préparation ; aucune reproduction terminée attestée.
Les totaux par projet ne seront calculés que depuis les metadata réellement
produits. Ne pas confondre les 134 traces officielles disponibles avec
134 reproductions locales. Les résultats E0/E1/E2 sur ce benchmark restent
à produire après finalisation et revue des preuves.
