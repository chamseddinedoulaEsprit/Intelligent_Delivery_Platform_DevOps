# Collecte hold-out Sprint 3a — procédure prête, non exécutée

Les méthodes sont figées dans `artifacts/gold-set-holdout/FROZEN.json` (2026-10-25). La mesure refuse le hold-out si le SHA-256 de `hybrid_excerpt.py`, `log_windows.py` ou `measure.py` change. Les six dépôts ci-dessous sont absents du manifeste du jeu initial au moment du gel. N'utilisez pas les résultats du jeu initial pour modifier ces règles.

Depuis la **racine du dépôt**, dans le **même terminal PowerShell**, saisir le jeton sans l'afficher puis collecter en lecture seule :

```powershell
$env:GH_T = [System.Net.NetworkCredential]::new('', (Read-Host 'GitHub token' -AsSecureString)).Password
$py = '.\devops_portal\.venv\Scripts\python.exe'
& $py -B artifacts\gold-set\collect_candidates.py --directory artifacts\gold-set-holdout --max-runs 30 --repository pallets/flask --repository fastapi/fastapi --repository aio-libs/aiohttp --repository python-poetry/poetry --repository sphinx-doc/sphinx --repository scrapy/scrapy
& $py -B artifacts\gold-set\make_annotation_sheet.py --directory artifacts\gold-set-holdout
```

1. Vérifier le nombre de logs réellement collectés dans le reçu et `manifest.json`. Viser **≥ 15 logs** issus de dépôts non vus ; si le seuil manque, signaler l'insuffisance avant toute conclusion.
2. Pré-annoter **indépendamment** à partir de `candidates/*.numbered.txt`, sans utiliser l'hybride, `decisive_windows` ni le moteur 1.01. Écrire les propositions séparément et laisser `annotations.csv` vierge à ce stade ; aucune annotation automatique n'est prévue.
3. Faire relire humainement chaque ligne et catégorie selon `artifacts/gold-set/ANNOTATION_GUIDE.md`, puis saisir seulement les annotations validées dans `artifacts/gold-set-holdout/annotations.csv` avec les initiales de l'annotateur.
4. Exécuter seulement après cette validation :

```powershell
& $py -B artifacts\gold-set\measure.py --directory artifacts\gold-set-holdout
```

5. Examiner `artifacts/gold-set-holdout/evaluation-baseline.md` et son `N_groupes`. Si les empreintes ont changé, la mesure s'arrête : ne pas regeler les méthodes pour rendre ce jeu mesurable.
