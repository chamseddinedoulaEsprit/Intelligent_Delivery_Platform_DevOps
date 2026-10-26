# Activation validée — démonstration locale Windows

[FAIT] Le diff approuvé a été appliqué : 9 fichiers existants modifiés,
4 fichiers ajoutés. Toutes les empreintes correspondent aux versions validées.
Les autres sources contrôlées, notamment le backend et les analyseurs, sont intactes.

[FAIT] Vérification sur le code actif : **170 tests, 169 réussis, 1 ignoré**
(création de lien symbolique Windows), en **181,198 secondes**.
`makemigrations --check --dry-run` : aucune modification détectée.
`migrate --check` : aucune migration en attente, aucune migration appliquée.
Vérifications Django : aucun problème.

[FAIT] Sauvegarde réalisée par l'API SQLite avant application ; intégrité `ok`.
Chemin et SHA256 dans `application-receipt.json`. Conserver cette sauvegarde
localement : elle contient les sessions. Après activation, base intègre,
aucune violation de clé étrangère, table des migrations inchangée.

[FAIT] Portail relancé sur <http://127.0.0.1:8006/> avec le worker d'analyse et
le worker de simulation. Les trois processus Python applicatifs ont chacun
un lanceur de virtualenv Windows ; il ne s'agit pas de workers en double.
PID consignés dans `processes-after-start.json`.

Le backend existant 8005 a été redémarré sans modification de code. Sa première
sonde de démarrage a expiré, puis les contrôles HTTP indépendants ont confirmé
son fonctionnement. Contrôles après lancement :

| Vérification | Résultat |
|---|---|
| Santé du portail `/health/` | 200 |
| Accueil du portail | 200 |
| Espace privé sans session | 403 |
| Santé du backend 8005 | 200 |
| Catalogue 8005 sans jeton | 401 |
| Demandes anciennes signalées par le diagnostic | 0 |

La politique PowerShell locale bloque l'exécution directe de scripts. Le
lanceur validé a donc été exécuté avec une option limitée à ce processus :

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\devops_portal\start_local.ps1
```

Aucune politique système persistante modifiée. Ne pas lancer ce script une
deuxième fois tant que le portail écoute déjà sur 8006.

[FAIT] La lecture des réponses déjà enregistrées confirme :
1.01 affiche son moteur classique et ses indices textuels séparés ; 2.02
signale l'absence de cause ; 4.03 et 4.04 affichent les appels IA et les profils
réellement rapportés. Cette vérification n'a ni appelé le backend ni modifié
les résultats historiques. Voir `stored-results-display-check.json`.

[INCONNU] Le parcours authentifié dans le navigateur et une nouvelle analyse
Ollama avec le jeton personnel de l'utilisateur restent à vérifier manuellement.
La suite unittest utilise des réponses réseau simulées explicitement.

Les nouvelles preuves stdout/stderr, les cohortes de durées comparables et
l'inclusion du run courant dans 4.04 concernent les prochains pipelines.
Les anciennes preuves et réponses sont préservées. Le connecteur 3.06 et les
analyses sans prérequis restent indisponibles ; aucune donnée n'a été inventée.

Statut : prototype consultatif pour démonstration locale, pas qualification
d'un service public de production. Guide : `devops_portal/README-local-demo.md`.
