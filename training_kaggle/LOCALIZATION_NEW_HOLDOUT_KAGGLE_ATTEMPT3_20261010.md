# Tentative Kaggle de reproduction 3 — 2026-10-10

[FAIT] Le téléchargement du binaire Temurin 11.0.32.1+1, son SHA256 et son
extraction ont réussi. Le précontrôle s'est arrêté parce que le glob cherchait
`jdk-11.0.32+1`, tandis que le répertoire réel est `jdk-11.0.32.1+1`.
La trace de l'erreur est conservée dans
`results/defects4j-new-holdout-repro-attempt3/`. Aucun checkout de bug n'a eu
lieu.

[FAIT] La seule correction de version 4 est le nom du répertoire du JDK dans le
précontrôle et son invocation. Les fichiers téléchargés sont comparés à la même
empreinte locale épinglée. La file, le script de reproduction, Defects4J et ses
limites restent autrement inchangés.
