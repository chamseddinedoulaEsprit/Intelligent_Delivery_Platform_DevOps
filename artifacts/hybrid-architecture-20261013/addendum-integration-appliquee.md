# Addendum d?int?gration ? 13 octobre 2026

[FAIT] Cet addendum actualise le rapport artifacts/rapport-architecture-hybride.md et conserve ses mesures de sc?narios. L?utilisateur a explicitement valid? les deux fichiers platform_lab/api.py et platform_lab/dashboard.html. Le diff propos? a ?t? appliqu? exactement ; SHA256 avant/apr?s et empreinte du diff dans integration-appliquee.json. Les imports confirment l?h?ritage de HybridRuntimeMixin et HybridHandlerMixin. **74 tests passent en 2,304 secondes apr?s int?gration** ; journal unittest-post-integration.log. Aucun paquet install?, operations.py et le test de 21 inchang?s.

[FAIT] V?rification HTTP r?elle sans jeton : port 8003 ferm? ; port 8005 actif, /health/live r?pond 200, la page ne r?f?rence pas hybrid-dashboard.js, la nouvelle ressource ne r?pond pas 200. Le port 8005 utilise la pr?sentation model_workflow.server, qui remplace le worker et le front de platform_lab et intercepte d?j? deux anciennes routes d?analyse. **Le branchement approuv? de platform_lab ne suffit donc pas pour cette pr?sentation.** Aucun r?sultat API?navigateur n?est revendiqu?.

[FAIT] Diff compl?mentaire pr?t, non appliqu? : integration-presentation-proposee.diff. model_workflow/server.py : import de l?extension, branche dans son worker avant les traitements existants, d?l?gation explicite des quatre routes au nouveau handler. model_workflow/dashboard.html : remplacement du montage de l?ancien panneau ? deux analyses par le panneau commun ? quatre analyses. Ni logique de profil ni autres routes modifi?es par cette proposition.

[FAIT] WSL reste inaccessible : tentative normale wsl.exe --list --quiet, erreur E_ACCESSDENIED. Pas de contournement. Le runtime Linux utilise fcntl, absent du Python Windows ; pas de faux remplacement. Le serveur en cours n?a pas ?t? arr?t?. Le red?marrage Ubuntu sera n?cessaire apr?s validation et application du compl?ment.

[FAIT] Autre blocage inchang? : coverage.py absent. Le mini-d?p?t a ses vrais commits et un test pass?, mais aucun rapport de couverture ex?cut?. Commande propos?e seulement : python -m pip install coverage==7.10.7, de pr?f?rence dans l?environnement d?di? d?crit dans hybrid_analyzers/README.md. Pas d?installation effectu?e.

[INTERPR?TATION] La suite raisonnable est de valider le compl?ment pour la pr?sentation effectivement utilis?e, puis relancer ce service dans Ubuntu et v?rifier les quatre analyses dans le navigateur. Les tests hors r?seau ne prouvent pas cette activation.

[INCONNU] Fonctionnement complet sur le service 8005 apr?s red?marrage, qualit? s?mantique des explications et sc?nario r?el de couverture : ? v?rifier. Statut conserv? : prototype consultatif ; aucune ex?cution d?clench?e.

```powershell
python -m hybrid_analyzers.run_tests
```
