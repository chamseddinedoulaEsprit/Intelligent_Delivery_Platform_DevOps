# Préparation du fine-tuning de localisation dans le code

État le plus récent (11 octobre 2026) : les références Defects4J de la révision figée ont été récupérées et vérifiées. L’audit structurel pré-score puis le scoring post-gel ont été exécutés. Sur 24 cas, 17 sont évaluables pour le chevauchement faible avec les patchs et 7 ont la cible absente du pool. Qwen B obtient 2/17 Top-1, contre 3/17 pour le premier candidat mélangé, 8/17 pour BM25 et 25,0 % en moyenne aléatoire; décision gelée : « aucune valeur de classement démontrée ». Détails : `LOCALIZATION_24_POSTSCORE_ANALYSIS_20261011.md` et le JSON détaillé sous `results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/`. Le garde-fou a accepté les 24 sorties, dont 18 abstentions; aucune revue humaine n’est faite. Maintenir le profil prototype, route désactivée, sans adaptateur ni affirmation de causalité/expertise. Le registre des 16 idées est `../docs/PLAN_COMPLETION_16_IDEES_20261011.md`; il s’agit d’un plan, pas de 16 profils entraînés et validés.

Préparation one-shot datée du 10 octobre 2026 : protocole gelé dans
`LOCALIZATION_RANKING_ONE_SHOT_ADDENDUM_20261010.md`, empreintes dans
`LOCALIZATION_RANKING_ONE_SHOT_HASHES_20261010.json`, entrées exactes dans
`datasets/localization-ranking-test-v4/test-inputs.jsonl`. Les 18 candidats
sont mélangés (seed 20261010), les métadonnées de rang/provenance retirées et
les liens candidat-preuve vérifiés. **Aucune génération Kaggle n'est lancée** :
la phase 2 attend l'accord explicite. L'association du chemin, du nom et de la
longueur d'extrait à la cible faible ne peut être auditée qu'après le gel des
sorties et l'ouverture des références; elle est actuellement inconnue.

Suite du 10 octobre 2026 : analyse hors ligne des trois `invalid_json`, formulaire
Chart-1 pour la revue humaine des citations et état de la décision dans
`LOCALIZATION_HF_INVALID_JSON_AND_REVIEW_20261010.md`. Le formulaire humain reste
non rempli. Protocole de benchmark de classement préenregistré :
`LOCALIZATION_RANKING_BENCHMARK_PREREGISTRATION_20261010.md`. Les entrées test
Defects4J ont été enrichies par BM25 sur les worktrees buggy, sans ouvrir les
références : 18 cas, trois projets, au moins trois chemins candidats distincts
par cas, aucune cible de patch dans les messages (`datasets/localization-ranking-test-v3/`).
SHA256 des entrées :
`690be1f903024325e2376632bc0e6f80d244e896f8b22ac3d64ecb755febad3f`.
Le critère « la cible patch n'est pas toujours première » reste à vérifier après
la campagne et l'ouverture séparée des références; les distracteurs sont
retrouvés automatiquement et ne sont pas encore validés comme négatifs causaux.
Aucun score n'a été produit. Détails et vérifications :
`LOCALIZATION_RANKING_INPUTS_STATUS_20261010.md`.

État actualisé du 10 octobre 2026 : le kernel privé Kaggle d’évaluation Hugging Face a terminé (version 7). Les résultats et empreintes vérifiées sont dans `results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/`; l’analyse détaillée est dans `LOCALIZATION_HF_EVALUATION_STATUS_20261010.md`. Sur 8 exemples, B-base atteint 7/8 conformité et acceptation garde-fou (87,5 %), sous le seuil de 90 %. B-adaptateur : 6/8; A-base : 4/8 acceptés; A-adaptateur : 3/8. Six cas sur huit n’ont qu’un fichier candidat unique qui chevauche le patch; un diagnostic aléatoire répété obtient donc 87,62 % Top-1 moyen et 100 % Top-3. Cette validation mesure peu le classement. L’adaptateur n’a pas démontré d’amélioration.

Le jeu synthétique d’abstention donne 8/24 abstentions correctes pour la base et 1/24 pour l’adaptateur; il dérive de 8 dossiers parents. La revue humaine des citations (20 lignes) reste en attente. La condition C n’a pas été exécutée, car `lm-format-enforcer` était absent. Il s’agit d’une évaluation Qwen Hugging Face, pas de la route Ollama. Maintenir le statut prototype, le garde-fou fermé, sans activation ni nouvel entraînement sur la base de ces résultats. Le chevauchement avec les fichiers du patch ne valide pas la causalité.

Audit B sans nouvelle génération : les six cas à chemin candidat unique sont détaillés séparément des deux cas à plusieurs chemins dans `LOCALIZATION_HF_EVALUATION_STATUS_20261010.md` et `results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/diagnostic/condition-b-case-audit.json`. Aucun score agrégé n’est donné pour les cas à candidat unique.

Les échecs antérieurs restent conservés sous `results/localization-hf-eval-kaggle-v1-attempt5/` et `attempt6/`; le rapport détaille leurs causes et corrections. Le notebook utilisé est `kaggle-localization-hf-eval-v1/evaluation.ipynb`.

Diagnostic complémentaire du 10 octobre 2026 : les sorties archivées ont été
comparées à un classement par premier candidat et à un BM25 appliqué aux seuls
extraits candidats. Le premier candidat donne 7/8 en Top-1, comme les deux LLM
si l’on ignore le schéma ; BM25 donne 6/8 Top-1 et 8/8 Top-3. Un garde-fou
fail-closed atteint 8/8 schémas en rejetant les sorties incomplètes et en
s’abstenant, sans améliorer la localisation. Le garde-fou fichier-preuve
accepte 4/8 sorties de base et 2/8 de l’adaptateur ; les autres sont rejetées
en abstentions. Aucun nouveau modèle n’a été généré ou entraîné. Détails : `LOCALIZATION_WEAK_RUN_DIAGNOSTIC.md` et
`results/localization-weak-patch-v1-completed-v2/diagnostic/paired-baselines.json`.
La voie Qwen porte sur les fichiers de code et reste distincte du profil runtime
2.03 existant, qui localise des composants/configurations. La route dédiée
`POST /api/code-localization` est implémentée mais désactivée par défaut ; elle
attend un tag Ollama Qwen configuré et n’utilise pas l’adaptateur HF. Voir
`LOCALIZATION_PROFILE_203_INTEGRATION.md`.

Mise à jour du 10 octobre 2026 : le fine-tuning faible QLoRA est terminé.
Sur 8 dossiers de validation, l’adaptateur obtient 3/8 schémas valides et
3/8 localisations en chevauchement avec le patch, contre 4/8 et 4/8 pour Qwen
de base. Il n’améliore donc pas cette mesure. Le smoke test est passé, deux
époques ont été exécutées et les artefacts sont dans
`results/localization-weak-patch-v1-completed-v2/`. Le rapport détaillé est
`LOCALIZATION_WEAK_SUPERVISION_V1.md`; le kernel privé est
`https://www.kaggle.com/code/chamsdl/idp-qwen3-localization-weak-patch-v1`.
Ces labels restent faibles : aucune causalité ni expertise n’est revendiquée.
La voie avec revue humaine demeure intacte.

État historique avant le run faible : voir
`LOCALIZATION_REVIEW_PROGRESS_V5.md` et le guide
`LOCALIZATION_HUMAN_REVIEW_GUIDE.md`. Les pages interactives sont
`datasets/localization-answer-review-v2/review_app.html` (74 train) et
`datasets/localization-validation-answer-review-v3/review_app.html` (18
validation). L'audit complet est
`datasets/localization-technical-audit-v9/review.html`. Il reste 0 annotation
humaine admise ; le run faible ultérieur est décrit plus haut.

Mise à jour du 10 octobre 2026 : les propositions de réponse, la validation
séparée, le convertisseur d'admission et les contrôles sont décrits dans
`LOCALIZATION_REVIEW_PROGRESS_V2.md`. Il y a toujours 0 annotation humaine
admise et aucun nouveau fine-tuning lancé. Les chiffres ci-dessous décrivent
l'état historique antérieur à cette mise à jour.

Le run de validation de la consigne v2 est récupéré dans
`validation-prompt-v2-results/frozen-comparison`. Ses générations et scores
originaux sont conservés. `schema_error_audit.json` décrit chaque réponse
invalide : fichiers inconnus ou doublonnés, candidats sans preuve, un JSON
invalide pour RCAEval. Aucune erreur `invalid_status` ne subsiste.

Qwen de base reste la référence : 14/18 schémas valides et 8/18 fichiers de
correctif retrouvés au premier rang, contre 11/18 et 5/18 pour le synthétique,
11/18 et 3/18 pour RCAEval. Cela concerne les cas disponibles de validation,
pas la vérité causale ni un nouveau test indépendant.

La préparation train exclut Chart, Mockito, JxPath, Compress, Jsoup et Time.
74 cas sont reproduits parmi les 86 cas train ; 12 sont des timeouts.
`prepare_localization_review.py` exporte une file de revue séparant l'entrée
des références. Le fichier du correctif propose une cible de supervision
faible ; il n'est jamais introduit dans le message utilisateur.

Les exemples proposés apprennent le chemin exact parmi les candidats, les
identifiants de preuves, la confiance nulle et l'abstention lorsque la couverture
est insuffisante. Les réponses sont des gabarits prudents à relire, pas des
explications causales annotées. L'ordre des fichiers du correctif ne fournit
pas de jugements de classement. Les limites de couverture restent visibles.

Avant entraînement : examiner chaque réponse et signature d'erreur, compléter
les preuves et le code manquants, vérifier licences/confidentialité et admettre
explicitement les annotations retenues. Aucun nom de reviewer ni approbation
humaine n'est généré. Le contrat du trainer historique doit aussi être adapté
explicitement au nouveau schéma ; les brouillons ne sont pas directement SFT.

Entraînement envisagé ensuite : adaptateur QLoRA de localisation, base Qwen
figée, paramètres choisis sur validation, suivi séparé du respect du schéma,
des citations, de la localisation et des abstentions. Un nouveau test non
observé sera nécessaire avant une conclusion d'expertise. Aucun entraînement
supplémentaire n'a été lancé par cette préparation.
