# Delivery Workspace ? application Django s?par?e

[FAIT] 16 analyseurs existants accessibles par API authentifi?e ; routage contr?l? par ?tape : commit/revue, CI, livraison, exploitation, incident. Les quatre objectifs m?tier sont affich?s. Aucun fichier ant?rieur ? ce travail n?a ?t? modifi?. Aucun fine-tuning ni ouverture du test ferm? 1.01.

[FAIT] 11 tests unittest/Django passent : autorisation et isolation des sessions, CSRF, sch?ma et identifiants interdits, repli r?seau, absence de r?p?tition des soumissions en timeout, persistance des jobs et ?chappement HTML. V?rification Django : aucune anomalie d?tect?e.

[FAIT] Essai HTTP authentifi? complet : planification Ollama r?elle ? analyse 1.01 du service existant ? passage du log rendu dans la page HTML. Source de routage llm, mod?le idp-qwen3-iac-305:contract-v2-q4_k_m, 22,093 secondes pour la planification. Le mod?le de base pr?vu n?est pas install? ; le tag utilis? pour cet essai est explicite et configurable. Les tags des sp?cialistes restent configur?s dans le serveur existant.

[FAIT] D?p?t Git de simulation g?n?r? localement : commits succ?s/r?gression/correction, tests unittest r?ellement ex?cut?s (codes 0/1/0), logs, diff -U0, SHA et manifest. Une deuxi?me simulation comprend un workflow GitHub Actions ; ce workflow n?a pas ?t? ex?cut? sur GitHub. Aucun rapport de couverture ou dur?e GitHub n?a ?t? invent?.

[INTERPR?TATION] Le prototype permet de pr?senter et tester le parcours orchestr?. Un seul choix de routage r?ussi ne mesure pas la pertinence g?n?rale de l?orchestrateur. Les garde-fous limitent les outils s?lectionnables ; ils ne rendent pas les diagnostics des sp?cialistes automatiquement fiables.

[INCONNU] Fiabilit? sur les d?p?ts et CI r?els du client, performances sous charge, ergonomie dans un navigateur, qualit? du routage sur les 16 r?les. Aucune validation de production ni de gain m?tier mesur?.

## Reproduction

Voir devops_portal/README.md. Commandes :

```powershell
devops_portal/.venv/Scripts/python devops_portal/manage.py test console -v 2
devops_portal/.venv/Scripts/python devops_portal/simulate_commits.py
devops_portal/.venv/Scripts/python devops_portal/verify_live.py
```

verify_live.py cr?e une nouvelle analyse consultative r?elle et utilise le jeton local en m?moire sans l?imprimer. Le serveur 8005, le serveur Django 8006 et le worker sont requis.

## Avant production

Authentification nominative/SSO, gestion s?curis?e des secrets, connecteurs CI avec webhooks sign?s et idempotence, base et worker supervis?s, reprise contr?l?e des jobs interrompus, r?tention des journaux, HTTPS, sauvegardes et test de restauration. Le contr?le Django --deploy est ex?cut? avec une configuration de production temporaire, sans publier le service. Il ne remplace pas ces travaux ni les tests sur projets r?els.

L?interface propose un plan, puis le lancement des analyses consultatives. Aucune action de d?ploiement ou de rem?diation n?est ex?cut?e. Les erreurs et donn?es manquantes restent visibles. La sortie du worker indique la fin du traitement, pas une certification des r?sultats.
