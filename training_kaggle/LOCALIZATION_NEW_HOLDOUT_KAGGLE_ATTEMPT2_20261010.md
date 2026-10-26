# Tentative Kaggle de reproduction 2 — 2026-10-10

[FAIT] Le kernel privé version 2 est passé à l'état Kaggle `ERROR`. Les
commandes d'extraction des sorties n'ont fourni aucun fichier ni journal dans
le dépôt. La cause exacte et le nombre éventuel de cas démarrés sont donc
`[INCONNU]`; ils ne sont pas déclarés comme zéro.

[FAIT] La file réservée, les limites de reproduction, le script, Defects4J
8c16da8230843cdc918eaf4ddb449637f02b83c6 et le binaire JDK visé sont restés
identiques à la tentative 1. La seule correction de version 2 était le chemin
du binaire Temurin 11.0.32.1+1. Comme ses artefacts ne sont pas récupérables,
cette correction n'est pas considérée comme validée.

[FAIT] La version 3 utilise la même configuration et encode explicitement le
caractère `+` du tag GitHub en `%2B`. Les sorties des versions précédentes ne
sont pas écrasées.
