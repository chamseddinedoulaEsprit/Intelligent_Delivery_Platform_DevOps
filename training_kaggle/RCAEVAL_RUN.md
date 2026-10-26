# Campagne Qwen3 sur RCAEval

Notebook privé : https://www.kaggle.com/code/chamsdl/idp-qwen3-rcaeval

Version 1 soumise le 8 octobre 2026. Le corpus contient les 90 cas RE2-SS officiels à la révision `afeacb11bcc94dadfd1c8f483ee4377b2b8b614e`. Il s'agit de télémétries mesurées dans un laboratoire avec pannes injectées, pas d'incidents de production.

Deux tâches par cas : localisation du service et proposition prudente de cause. Les 60/15/15 incidents train/validation/test produisent 120/30/30 conversations. Les répétitions d'une même paire service/panne et les deux tâches d'un incident restent ensemble. Les noms de cas qui encodent les labels ne sont pas dans les prompts. Le même système Sock Shop et les mêmes services existent dans les trois partitions : aucune généralisation inter-systèmes n'est démontrée.

Le prétraitement utilise les cinq minutes avant et après l'injection pour résumer les écarts de métriques et extraire quelques logs d'erreur. L'instant d'injection vient du benchmark ; sa disponibilité ne simule pas un détecteur opérationnel. Les dates d'ingestion ne sont pas fournies : le temps d'observation est une hypothèse documentée. Les explications sont des gabarits prudents, pas des annotations expertes de causalité. La référence de preuve identifie l'ensemble fourni ; elle ne mesure pas la sélection de preuves causales.

Contrôles exécutés : admission des 180 conversations, séparation des familles, champs des prompts, syntaxe du notebook et 11 tests logiciels réussis. La soumission Kaggle est confirmée ; les métriques GPU et les résultats de cette campagne restent à récupérer. Aucun adaptateur de cette campagne n'est promu dans le workflow.

BugSwarm, Defects4J et les autres sources ne sont pas inclus dans cette version. Leur intégration reste à réaliser après inspection des artefacts et labels. Cette campagne couvre deux tâches et ne constitue pas l'entraînement complet des 16 idées.

Artefacts locaux : `datasets/rcaeval-re2ss-v1/`, `datasets/raw/rcaeval/`, `submission-rcaeval-v1/`. Les notices de licence MIT des auteurs et le manifeste de provenance sont conservés.
