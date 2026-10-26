# Dossier de clôture proposé — profil 2.03 / localisation de code

Date : 2026-10-11 (Africa/Tunis)  
Statut du dossier : présenté au propriétaire pour approbation.  
Statut recommandé du profil : **prototype — usage interne non validé**.

Les protocoles historiques et leurs résultats restent inchangés. Ce dossier les inventorie et consigne leur état; il ne transforme pas des préparations en exécutions et ne vaut pas approbation de clôture.

## Décision de clôture proposée

[FAIT] Les évaluations Hugging Face archivées n'établissent pas de valeur de classement supérieure aux références simples selon les règles déjà gelées. L'évaluation v2 conclut explicitement « aucune valeur de classement démontrée ».

[FAIT] L'adaptateur faible n'a pas amélioré la mesure de chevauchement avec le patch sur ses 8 cas de validation (3/8 contre 4/8 pour la base). Ce signal est une supervision faible, pas une mesure de causalité.

[FAIT] La route réelle Ollama n'a pas été validée de bout en bout et reste désactivée par défaut. Les résultats Hugging Face ne valident pas cette route.

[INTERPRÉTATION] La décision prudente est de clore le cycle actuel en conservant le profil comme prototype, sans activation de route, sans nouvel entraînement et sans le présenter comme assistance validée. Une réouverture exigerait les critères ci-dessous et un accord explicite.

## Résultats établis et limites

[FAIT] Le run Hugging Face v2 porte sur 24 prompts (Compress 8, Jsoup 8, Time 8), modèle Qwen/Qwen3-4B-Instruct-2507 à la révision `cdbee75f17c01a7cc42f958dc650907174af0554`, NF4, base seule, consigne B, temperature 0, seed 42 et 512 nouveaux tokens. Il a produit 24 sorties acceptées par le garde-fou : 6 réponses `candidate`, 18 `model_abstained`, 0 rejet par le garde-fou. La cible faible est absente du pool dans 7 cas; 17 cas sont évaluables selon la règle figée.

[FAIT] Sur ces 17 cas, les mesures de chevauchement faible sont : Qwen Top-1 2/17, Top-3 4/17, MRR 0,157; premier candidat mélangé 3/17, 15/17, 0,461; aléatoire moyen 25,0 %, 75,2 %, 0,521; ordre de sélection 13/17, 16/17, 0,858; BM25 8/17, 16/17, 0,672. La règle préenregistrée conclut « aucune valeur de classement démontrée ». BM25 et l'ordre de sélection sont signalés comme baselines non indépendantes. Le bootstrap par cas ignore la corrélation par projet.

[FAIT] La cohorte historique annoncée comptait 18 dossiers (Chart 8, JxPath 8, Mockito 2); la campagne HF v7 rapportée a consommé 8 dossiers, dont plusieurs avec un seul candidat distinct. [INTERPRÉTATION] Ces 8 cas mesurent peu le classement. [INCONNU] Le décompte de candidats des 10 dossiers historiques non consommés n'est pas établi par le rapport de campagne et ne doit pas être inféré. L'évaluation HF v7 donne, sous B, 7/8 conformité/acceptation pour la base et 6/8 pour l'adaptateur. La condition C n'a pas été exécutée faute de bibliothèque de décodage contraint vérifiée.

[FAIT] Le jeu synthétique d'abstention antérieur rapporte 8/24 abstentions attendues correctes pour la base et 1/24 pour l'adaptateur; les 24 variantes proviennent de 8 incidents parents. Cette taille et cette dépendance ne permettent pas une conclusion générale.

[FAIT] Le fine-tuning QLoRA faible (38 exemples train, 8 validation, deux époques) est terminé. Le résultat validé par chevauchement patch ne montre pas d'amélioration. Ce label ne prouve ni la cause ni la qualité d'une explication.

[FAIT] La revue humaine des citations/explanations reste non effectuée. La pertinence sémantique des citations, la validité des abstentions, la localisation causale, la généralisation et le comportement en production sont donc inconnus.

[FAIT] La reproduction de développement Kaggle est `COMPLETE`. Ses artefacts bruts ont été téléchargés dans `artifact-archive/development-reproduction-v1-20261011/` et conservés sans analyser leurs mesures pour la décision de clôture. Le hash du ZIP téléchargé correspond au hash déclaré par son sidecar. Cette reproduction concerne Codec/Csv/Gson; elle n'est ni une génération de modèle ni une évaluation.

[FAIT] Réservation contrôlée dans le catalogue Defects4J figé : Collections 9–12 sont des identifiants actifs; le rapport de contrôle préexistant indique que les IDs parents et réserves des cinq projets sont actifs. La supposition que seuls Collections 25–28 étaient actifs ne s'applique pas à cette révision.

## État des expériences et protocoles

| Élément | État au 2026-10-11 | Motif / portée |
|---|---|---|
| QLoRA faible + validation 8 cas | [FAIT] exécuté | Résultats et limites consignés dans `LOCALIZATION_WEAK_SUPERVISION_V1.md`; aucun bénéfice montré. |
| Évaluation HF v7, jeu ancien de 8 | [FAIT] exécutée | Protocole limité; C non exécutée faute de dépendance compatible vérifiée. |
| Évaluation HF one-shot v2, 24 prompts | [FAIT] exécutée | Résultats dans `LOCALIZATION_V2_DECISION_REPORT_20261011.md`; décision gelée appliquée. |
| Tentative benchmark 18 cas v1 | [FAIT] abandonnée | Le rapport de construction donne 0/18 prompts sous 4 096 tokens; tentative conservée, aucune génération sur ces entrées. |
| Tentative de construction 24 cas v1 | [FAIT] abandonnée | 0 cas dans le budget figé; les entrées et empreintes historiques restent archivées. |
| Reproduction de développement Codec/Csv/Gson IDs 9–12 | [FAIT] terminée, artefacts archivés | Mesures contenues dans l'archive volontairement non interprétées dans cette clôture; pas de génération. |
| Reproduction/évaluation scellée JacksonCore/JacksonDatabind | [FAIT] non lancée | Cohorte maintenue scellée selon le point d'arrêt convenu. |
| Consigne C / comparaison de modèles sur T4 | [FAIT] préparée sur papier, non exécutée | Pas de préflight mémoire T4 ni de chargement des modèles; aucun modèle choisi par résultats. |
| Benchmark d'abstention de 40 prompts | [FAIT] protocole préparé, cas non construits | La contrainte stricte sur les preuves portant un champ `file` est incompatible avec l'interdiction de lien candidat pour les variantes d'abstention; le protocole prévoit l'arrêt si l'audit échoue. Aucune génération. |
| Revue humaine des 20 citations | [FAIT] non effectuée | Le gabarit existe; aucun jugement humain ne doit être attribué à l'assistant. |
| Évaluation de bout en bout Ollama / endpoint | [FAIT] non exécutée | Serveur/tag exacts non vérifiés dans cette clôture; route maintenue inactive. |

## Conditions minimales de réouverture vers une assistance encadrée

[FAIT] Les seuils d'acceptation déjà préenregistrés exigent au minimum : acceptation par le garde-fou ≥ 90 %, fichiers autorisés et preuves existantes/associées à 100 %, aucune autorisation d'exécution, abstention correcte sur un jeu dédié, et revue humaine favorable des citations. Une violation d'autorisation d'exécution ou un fichier non autorisé non rejeté impose un arrêt.

[INTERPRÉTATION] Avant un usage même interne comme assistance encadrée, il faut en plus : (a) une campagne end-to-end sur le chemin réellement servi, avec la configuration exacte enregistrée; (b) une cohorte indépendante assez discriminante pour classer au moins trois fichiers source par cas; (c) une évaluation séparée des cas de réponse et d'abstention; (d) revue humaine aveugle des preuves; (e) résultats satisfaisant les seuils sans réparation des sorties; (f) accord explicite du propriétaire pour toute activation derrière feature flag. Le profil actuel n'atteint pas ces conditions.

## Affirmations interdites

- [FAIT] Ne pas qualifier le modèle d'expert, de validé, de causalement correct ou prêt pour production.
- [FAIT] Ne pas dire que QLoRA améliore la base, que le modèle dépasse une baseline, ni que le résultat HF valide Ollama.
- [FAIT] Ne pas présenter le chevauchement avec les fichiers du patch comme vérité de cause.
- [FAIT] Ne pas appeler une abstention correcte ou incorrecte sans oracle/humain approprié.
- [FAIT] Ne pas présenter une génération non exécutée, une revue non effectuée ou une cohorte scellée comme évaluée.

## Inventaire des artefacts

[FAIT] Les protocoles, rapports historiques, sorties brutes, entrées et empreintes préexistants sont conservés à leurs chemins d'origine; ce rapport ne les réécrit pas. Les principaux points d'entrée sont :

- `LOCALIZATION_V2_DECISION_REPORT_20261011.md` — décision de classement v2.
- `LOCALIZATION_HF_EVALUATION_STATUS_20261010.md` — campagne HF v7 et limites.
- `LOCALIZATION_WEAK_SUPERVISION_V1.md` — adaptation faible et résultat.
- `LOCALIZATION_HYBRID_CONTROL_STATUS_20261011.md` et `LOCALIZATION_HYBRID_PENDING_CHECKS_20261011.md` — état avant achèvement de la reproduction.
- `LOCALIZATION_HYBRID_PHASE1_STATUS_20261011.md` — réservation et séparation des cohortes.
- `LOCALIZATION_HYBRID_MODEL_COMPARISON_PROTOCOL_V1_20261011.md` — comparaison préparée, non exécutée.
- `LOCALIZATION_ABSTENTION_BENCHMARK_PROTOCOL_V1_20261011.md` et ses addenda — protocole seulement, sans corpus construit.
- `LOCALIZATION_24_INPUTS_V2_CONSTRUCTION_REPORT_20261011.md` et `LOCALIZATION_V2_DECISION_REPORT_20261011.md` — entrées gelées et run v2.
- `artifact-archive/development-reproduction-v1-20261011/hybrid-development-evidence.zip` — sortie brute du kernel de reproduction, SHA256 `21b9b6e7e93f335eef4f57c93e80a87b02492de12545e792bbf5c470f3dadc50`.
- `artifact-archive/development-reproduction-v1-20261011/archive_sha256.json` — sidecar source, SHA256 local `f80f8e5fbd7b18fec2a4ba0afd8934fd15dc295c8ea8f4c13472978b234a0675`.
- `artifact-archive/development-reproduction-v1-20261011/retrieval_sha256.json` — inventaire SHA256 de 246 fichiers téléchargés, empreinte du manifeste `95400afee66ea3542a72d9f555e867988eba2e806625de35d586d0a085558654`.

## Réouverture — liste de contrôle en 10 lignes

1. [FAIT] Le profil est toujours prototype et désactivé.
2. [FAIT] Ne pas toucher au contrat runtime 2.03 existant.
3. [FAIT] Ne pas brancher l'adaptateur faible.
4. [FAIT] Ne pas entraîner à nouveau sans nouveau corpus justifié.
5. [FAIT] Vérifier l'intégrité des entrées et sorties avec les SHA256 avant toute réutilisation.
6. [FAIT] Garder Jackson scellé jusqu'à autorisation explicite.
7. [FAIT] Résoudre la faisabilité du jeu d'abstention et ses labels avant toute génération.
8. [FAIT] Effectuer une revue humaine des preuves et citations avec le gabarit existant.
9. [FAIT] Réaliser un préflight T4 et l'évaluation Ollama séparément, sans confondre leurs résultats.
10. [FAIT] Comparer aux seuils préenregistrés; demander un accord explicite avant toute activation.

## Point d'arrêt

[FAIT] Le dossier de clôture est prêt pour examen. Le profil ne sera déclaré clos qu'après approbation du propriétaire. Aucun plan de travail sur les 16 idées n'a été ouvert dans ce dossier.
