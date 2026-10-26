# Int?gration active de l?architecture hybride ? 13 octobre 2026

[FAIT] Le branchement compl?mentaire demand? est appliqu? ? model_workflow/server.py et model_workflow/dashboard.html. Les quatre routes utilisent la file et le worker de la pr?sentation ; le panneau commun remplace l?ancien panneau ? deux analyses. Une correction de d?l?gation GET a ?t? n?cessaire pour servir le script depuis le handler r?el. Les profils existants, operations.py et le test scell? 1.01 n?ont pas ?t? modifi?s.

[FAIT] Acc?s WSL normal v?rifi? avec autorisation d?ex?cution ; le blocage pr?c?dent de la session sandbox est r?solu. Le script de red?marrage existant a v?rifi? l?identit? exacte du processus et l?absence de t?ches queued/running avant de relancer uniquement model_workflow.server : PID 10383. Aucun autre processus arr?t?, aucune installation.

[FAIT] V?rifications HTTP r?elles sur http://127.0.0.1:8005 : /health/live=200 ; page=200 avec r?f?rence au nouveau script ; /analysis/assets/hybrid-dashboard.js=200 avec SHA256 identique au d?p?t. Les quatre POST /analysis/critical-path, /analysis/change-coverage, /analysis/failure-excerpt et /analysis/flaky-test r?pondent 401 sans authentification. Aucun token consult? ou publi? pour ces sondages.

[FAIT] 77 tests hors r?seau passent sous Windows (2,188 s) et 77 sous le Python Ubuntu de l?application (1,616 s). Les tests suppl?mentaires utilisent les classes r?elles Handler et Runtime.work : quatre soumissions, traitement des t?ches, page, asset, authentification invalide. Le rendu DOM simul? reste distinct d?un navigateur r?el. Journaux : unittest-presentation-verified.log et unittest-ubuntu-integration.log.

[FAIT] Un avertissement sklearn appara?t sous Ubuntu : estimateurs s?rialis?s en 1.7.2 charg?s avec 1.9.1. Aucun paquet chang?. Contr?le compl?mentaire sur les 20 logs de validation, sans mod?le LLM ni test scell? : **20/20 passages identiques** aux pr?dictions fig?es de la baseline. Ce contr?le ne garantit pas la compatibilit? sur toutes les nouvelles entr?es. L?avertissement est conserv? dans ubuntu-tfidf-parity-verified.log.

[FAIT] Modes : le code calcule ; LLM optionnel explicitement configur? via LLM_MODEL ou client inject? ; validation puis repli. En l?absence de mod?le configur?, r?gles/gabarits. Le red?marrage ne choisit ni ne t?l?charge automatiquement Qwen. Les hypoth?ses restent consultatives, authorizes_execution=false.

[FAIT] couverture.py et Playwright absents du Python Ubuntu. La d?monstration r?elle de couverture 3.06 reste ? r?aliser avec un rapport r?ellement ex?cut? ; en son absence, needs_data. Aucun rapport fabriqu?. Les autres essais Ollama pr?c?dents restent archiv?s (1 acceptation, 4 replis sur 5 tentatives), pas relanc?s ici.

[INCONNU] Pas d?analyse authentifi?e r?elle soumise au service lors de cette cl?ture ; pas de parcours navigateur r?el. Le branchement et le service actif sont v?rifi?s, mais ces essais restent ? faire avec l?op?rateur. La s?mantique des explications n?est pas valid?e.

[FAIT] Pour afficher le nouveau panneau, ouvrir http://127.0.0.1:8005 puis actualiser sans cache (Ctrl+F5). Se connecter avec le jeton op?rateur habituel, s?lectionner l?analyse et fournir les observations JSON. Le panneau montre badges, faits, preuves et r?sultats. Une entr?e sans donn?es n?cessaires doit produire needs_data.

```powershell
python -m hybrid_analyzers.run_tests
```

[FAIT] Statut : **prototype consultatif**. Aucun fine-tuning, aucun test 1.01 ouvert, aucune ex?cution de rem?diation.
