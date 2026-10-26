# Fine-tuning des profils sélectionnés — 12 octobre 2026

[FAIT] Deux nouveaux entraînements ont été soumis : [3.05](https://www.kaggle.com/code/chamsdl/idp-profile-3-05-qlora) est terminé et ses artefacts ont été récupérés ; [4.04](https://www.kaggle.com/code/chamsdl/idp-profile-4-04-qlora) reste `RUNNING` au dernier contrôle. Les profils 1.07 et 4.03 avaient déjà terminé leurs entraînements ; ils ne sont pas réentraînés ici.

## Résultat vérifié du profil 3.05

[FAIT] Le processus Kaggle s'est terminé avec le code 0 sur une Tesla T4. Le smoke test puis l'entraînement complet ont exécuté des gradients finis. L'entraînement complet comprend quatre étapes, deux époques, une perte d'entraînement de 1,6916 et une perte de validation finale de 1,4136. Les poids LoRA ont changé. Les 33 empreintes du manifeste final ont été recalculées localement sans écart ; le SHA256 de l'adaptateur entraîné est `7c646bd50ce3317ff4fdbb723553d8dbce8d559776665095856bcf98e536307e`.

[FAIT] Sur les deux cas test, la base et l'adaptateur obtiennent exactement le même résultat opérationnel : 0/2 sortie conforme, 0/2 acceptée et 2/2 rejetée par le garde-fou. Les quatre générations se terminent naturellement (`eos`) entre 130 et 148 tokens ; ce ne sont pas des troncatures. La cause commune est `next_check: null`, alors que le schéma exige une chaîne. Aucun gain n'est démontré et aucune promotion n'est effectuée.

[INTERPRÉTATION] Le défaut observé est un problème de contrat de sortie, mais le corriger après avoir vu les deux cas test constituerait une optimisation sur ce test. Le jeu test de deux ressources est de toute façon trop petit pour établir la valeur du modèle. L'adaptateur 3.05 reste archivé et n'est pas installé dans Ollama ni activé dans l'application.

### Correction de contrat 3.05 v2

[FAIT] Une révision distincte a été créée après le diagnostic. Elle exige explicitement que `next_check` soit la chaîne non vide prévue, jamais `null`, et fournit le contrat JSON exact. Le garde-fou, les résultats calculés, les partitions et les paramètres de génération restent inchangés. Les deux anciens cas test ayant déjà été observés, leur réutilisation est déclarée comme diagnostic de format seulement, jamais comme évaluation indépendante de performance.

[FAIT] Les 33 cibles sont valides selon le schéma, les 15 tests de contrat/campagne passent, et le prompt maximal mesure 350 tokens. Le notebook figé a le SHA256 `1131e28a4faece5912a5829fc38caf1a69213782d04091995ec0f4dff6d84650`. Le kernel privé [3.05 contract v2](https://www.kaggle.com/code/chamsdl/idp-profile-3-05-contract-v2) a terminé avec le code 0 sur Tesla T4.

[FAIT] La v2 exécute quatre étapes avec 288 tenseurs de gradient finis à chaque étape ; les poids changent. Sa perte d'entraînement est 1,1442 et sa perte de validation finale 0,9430. Les 33 empreintes de sortie ont été recalculées sans écart. Le SHA256 de l'adaptateur est `ec3d95b524772759bacede50ea91f337d8d25d3fe117cd9413bd050d84070e90`.

[FAIT] Sur les deux anciens cas désormais diagnostiques, la base et l'adaptateur atteignent chacun 2/2 schémas valides, 2/2 acceptations, 2/2 décisions exactes et 2/2 citations exactes. Les quatre sorties finissent naturellement entre 132 et 167 tokens ; aucun rejet ni aucune troncature. La version est donc acceptable selon le contrat technique observé.

[INTERPRÉTATION] L'adaptateur ne démontre aucun avantage sur la base, qui atteint les mêmes résultats. Ces deux cas ont servi au diagnostic précédent et ne constituent plus un test indépendant. La v2 n'est donc pas promue comme meilleure que Qwen de base, n'est pas qualifiée d'experte et n'est pas activée automatiquement dans l'application.

## Sources et rôle réellement appris

[FAIT] Les sources téléchargées et leurs licences, révisions ou empreintes sont conservées dans `datasets/selected-next-public-v3-20261012/`. Le protocole y a été écrit avant l'acquisition. Les échecs locaux de préparation v1 et v2 sont conservés : argument de calcul manquant, puis lecture UTF-8 incorrecte sous Windows. Ils n'ont pas entraîné de modèle.

| Profil | Source | Train / validation / test | Partition |
|---|---|---|---|
| 3.05 — mauvaises configurations IaC | Fixtures Terraform publiées par Checkov, Apache-2.0, commit `0f2f7cdf16dc0b71f06e2d33bef097ae1f960446` | 18 / 13 / 2 | Familles de fixtures séparées |
| 4.04 — analyse descriptive CI | Snapshots publics de workflow runs GitHub, licences et commits des dépôts conservés | 30 / 60 / 57 | scikit-learn / Flask / FastAPI |

[FAIT] Checkov publie des [fixtures de contrôle](https://github.com/bridgecrewio/checkov/blob/main/docs/6.Contribution/Contribution%20Overview.md). Le corpus 3.05 utilise uniquement les ressources `aws_security_group` effectivement extraites ; les noms pass/fail et des dossiers de fixtures ne figurent pas dans les prompts. Le résultat supervisé est recalculé par l'outil existant du projet, pas recopié d'un label Checkov. Aucun scanner Checkov complet n'a été exécuté. Le périmètre est la règle réseau traitée par cet outil, pas toutes les mauvaises configurations IaC.

[FAIT] Le corpus 4.04 provient de l'[API officielle des workflow runs GitHub](https://docs.github.com/en/rest/actions/workflow-runs?apiVersion=2022-11-28#list-workflow-runs-for-a-repository), par fenêtres chronologiques disjointes de cinq runs. Les conclusions non prises en charge sont consignées. La durée utilisée est `updated_at - run_started_at`, un intervalle observé de métadonnées ; ce n'est ni une durée exacte d'exécution ni une mesure de facturation. L'outil du projet calcule les comptes et résumés avant la réponse du LLM.

[FAIT] Pour les deux profils, la supervision des explications est un gabarit dérivé du résultat d'un outil. `training_approved` reste faux ; aucune approbation ni revue humaine n'est inventée. Les données publiques réelles ne transforment pas ces explications en annotations expertes.

## Configuration et vérifications exécutées

[FAIT] Les notebooks figent Qwen/Qwen3-4B-Instruct-2507 à la révision `cdbee75f17c01a7cc42f958dc650907174af0554`, NF4, graine 42, rang LoRA 8, alpha 16, taux d'apprentissage 1e-4, deux époques et un smoke test de deux étapes. Le budget est 2 048 tokens, dont 512 pour la génération. La soumission demande `NvidiaTeslaT4` ; la présence du GPU et les étapes réellement exécutées seront vérifiées dans les sorties, pas déduites de la soumission.

[FAIT] Le contrôle tokenizer sans modèle donne un maximum de 271 tokens de prompt pour 3.05 et 569 pour 4.04. Les trois tests du contrat public passent : recalcul et partitions, rejet d'empreintes/résultats/approbations falsifiés, extraction et inspection des bundles des notebooks sans réseau ni modèle. Les contrôles existants GitBugs et NAB passent également.

[FAIT] Le bundle externe final de 4.04 a été réextrait localement ; les 30/60/57 exemples ont passé l'inspection du trainer et le recalcul des sources. `EXTERNAL_BUNDLE_CHECK.json` consigne les vérifications des empreintes du notebook et du bundle.

## Incident technique de soumission 4.04

[FAIT] Les premières soumissions 4.04 ont été rejetées par HTTP 400. L'inspection de la réponse API donne exactement : `The kernel source must be less than 1 megabytes in size.` L'alignement préalable du slug n'a pas corrigé cette cause. Les journaux des tentatives v1 et v2 restent conservés.

[FAIT] La tentative v3 attache un dataset privé contenant exactement le même bundle compressé ; elle vérifie son SHA256 avant extraction. Les exemples, partitions et paramètres d'entraînement sont inchangés. Le notebook mesure désormais 3 325 octets. La soumission v3 a été acceptée et le kernel est `RUNNING`.

[FAIT] SHA256 du bundle : `d1a1ab890ad40b9697da4639a7ef1f729eb8ef4b2a684e3faa8b6e04c557fb68`. Les empreintes des notebooks figurent dans leurs `PREPARATION.json` ; celles des données dans `SHA256.json`. Le script de soumission refuse désormais un notebook dépassant le plafond avant de contacter Kaggle.

## Limites et suite

[INTERPRÉTATION] Les deux cas test IaC sont insuffisants pour une conclusion générale. Les fixtures sont écrites à la main, les partitions IaC partagent un dépôt, les explications sont répétitives et la contamination du pré-entraînement reste possible. Les snapshots CI sont observés mais limités à trois dépôts et ne valident pas une performance prospective.

[INCONNU] Les pertes finales, poids d'adaptateur et résultats test du profil 4.04 ne sont pas encore disponibles. Le statut reste prototype ; rien n'est automatiquement installé ou activé dans l'application sur la seule foi d'un lancement.

[FAIT] Les douze autres profils sélectionnés n'ont pas de corpus admis dans le registre v3 : 1.01, 1.02, 1.04, 2.01, 2.02, 2.03, 2.08, 3.03, 3.04, 3.06, 4.02, 4.09. Les besoins manquants sont listés dans `selected-campaign-registry-real-v3-20261012.json`. Aucun entraînement de ces douze profils n'est revendiqué.

[INTERPRÉTATION] La prochaine étape pour 3.05 et 4.04 est de récupérer leurs journaux, vérifier les gradients, les poids et les empreintes, puis lire la comparaison sur les partitions prévues avant toute conversion Ollama. Pour les autres profils, l'admission de données adaptées à leur contrat précède l'entraînement ; lancer des gabarits seuls ne démontrerait pas une amélioration.
