# Retour arrière proposé

Aucune modification du portail principal n'a été faite. Pour abandonner la
proposition, conserver simplement le prototype source et ignorer
`application-diff.patch`. La copie isolée possède son propre commit de base
`d74382e` ; les copies de clé locale et de SQLite ont été retirées du dossier
de revue après les tests. Elle n'est pas le portail principal. Le patch inverse,
s'il était appliqué plus tard sur une copie de
revue propre, se vérifie avec `git apply --reverse --check` avant toute
opération. Aucune migration ni suppression de données n'est requise.
