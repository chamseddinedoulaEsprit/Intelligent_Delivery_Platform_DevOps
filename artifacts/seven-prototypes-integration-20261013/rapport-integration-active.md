# Sept prototypes int?gr?s ? 13 octobre 2026

[FAIT] Demande utilisateur d?int?gration ex?cut?e. Les sept endpoints et leurs alias /analysis/ sont branch?s dans model_workflow.server, servis par l?application authentifi?e http://127.0.0.1:8005. Panneau ? Sept analyses compl?mentaires ? prototypes ? charg? apr?s le panneau hybride existant. Queue durable, contr?le d?acc?s, taille/origine, refus d?entr?es sensibles et annulation existants r?utilis?s ; aucun FastAPI install? ni serveur parall?le lanc?. Source d?entr?e manquante => needs_data, jamais score invent?.

[FAIT] Diff pr?sent? et appliqu? ? model_workflow/server.py et model_workflow/dashboard.html. Empreintes avant/apr?s dans integration-appliquee.json. L?extension et son panneau sont dans pipeline_prototypes/application_extension.py et application_dashboard.js. Le premier test avait d?tect? une entr?e sensible accept?e : contr?le clean import? de platform_lab.store ajout?, rejets v?rifi?s avant int?gration. Aucun operations.py ni autre profil modifi?.

[FAIT] Premi?re v?rification r?elle sous Ubuntu : 1.02 a renvoy? error/AttributeError ? cause de la compatibilit? sklearn du pickle. Cette tentative est conserv?e dans authenticated-live-smoke.json. Correction : export de l?imputation, indicateurs de manque, standardisation, coefficients/interception de r?gression et calibration sigmoid vers JSON, calcul portable sans sklearn. Aucun r?entra?nement, aucune modification des donn?es ou des seuils. Parit? sur **8620 cas de validation**, erreur maximale **1,665 ? 10???**. Le test de 1.02 d?j? observ? n?est pas rouvert par cet export ; le test de 21 de 1.01 reste ferm?. Mod?le JSON et manifest sous portable-102/.

[FAIT] Red?marrage via le script existant qui v?rifie identit? du service et absence de t?ches queued/running, PID final 11044. La page r?elle r?pond 200 et charge le nouveau script ; SHA256 du script HTTP ?gal au fichier local. Les sept routes sans token r?pondent 401. Sept t?ches authentifi?es r?ellement soumises, toutes completed ; credentials uniquement en m?moire, jamais dans les traces publiques.

| Id?e | Statut r?el | Temps bout API/queue s | Origine de l?entr?e |
|---|---|---:|---|
| 1.02 | ok | 0.317 | actual_GADFPD_train_features |
| 2.01 | needs_data | 0.29 | empty_data_behavior_check |
| 2.02 | needs_data | 0.291 | empty_data_behavior_check |
| 2.08 | needs_data | 0.292 | empty_data_behavior_check |
| 3.03 | needs_data | 0.283 | empty_data_behavior_check |
| 3.04 | ok | 0.296 | actual_cfgdrift_pair |
| 4.02 | needs_data | 0.293 | empty_data_behavior_check |

[FAIT] Les tests d?entr?e vide pour cinq analyses contr?lent la d?gradation honn?te, pas leur performance m?tier sur donn?es compl?tes. 1.02 a utilis? les features d?une vraie ligne train GADFPD ; 3.04 une vraie paire cfgdrift admissible. Aucun nouveau benchmark, score ou label fiable invent?.

[FAIT] **104 tests unittest passent sous Windows (3,622 s) et Ubuntu (2,493 s)**. Auth/quota/origin/body-size, secret refus?, aliases, t?ches annul?es, worker r?el, coexistence du script hybride ant?rieur, DOM simul?, nombres/references, compatibilit? arithm?tique. Journaux unittest-portable-verified.log et unittest-ubuntu-portable.log. Pas de capture navigateur r?el ; rendu DOM simul? et page/script HTTP v?rifi?s.

[FAIT] Limites affich?es : 1.02 AP test 0,524 contre baseline historique 0,730, mod?le exploratoire et non promu comme am?lioration ; sa validation utilisateur autorise ce mode consultatif, pas une performance d?montr?e. 2.01/2.08/4.02 requi?rent toujours outcomes et labels, scores appris null. 2.02 causalit? hypoth?tique/confiance nulle ; LLM facultatif si LLM_MODEL explicitement configur?. 3.03 requ?tes OSV limit?es par donn?es/lock ; 3.04 diff?rence ne veut pas dire changement non autoris?. SHAP absent, aucune explication num?rique invent?e. Aucun lancement op?rationnel ni autorisation d?ex?cution.

[FAIT] Ouvrir http://127.0.0.1:8005, Ctrl+F5, se connecter avec le jeton habituel, s?lectionner une analyse dans le panneau compl?mentaire et fournir les observations JSON. Une aide pr?cise les champs attendus. Ne pas copier de secrets dans ces entr?es. Les r?sultats consultatifs, faits et preuves restent visibles, y compris en needs_data.

```powershell
python -m pipeline_prototypes.run_integration_tests
```

[INCONNU] Qualit? en production, revue s?mantique, exactitude de risques/rem?diations/propagation non appris, ergonomie navigateur r?elle : non ?tablies. Les besoins de donn?es du rapport sept prototypes restent ouverts. Statut de tout : **prototype consultatif**.
