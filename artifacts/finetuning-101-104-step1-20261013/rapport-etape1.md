# Étape 1 — Vérification des datasets 1.01 / 1.04

[FAIT] Date : 13 octobre 2026. Vérification des sources publiques seulement : archives originales, métadonnées, CSV, arborescences et trois fichiers de tests. Aucun corpus train/val/test construit, aucune cible générée, aucun modèle exécuté, aucune installation. Les fichiers préexistants de l'application et les profils protégés sont inchangés. Statut : prototype ; aucune autorisation d'exécution.

[FAIT] « Compté » signifie une opération exécutée dans cet audit. « Publié » signifie un chiffre donné par les auteurs. Un volume après filtrage complet, déduplication, contrôle des licences des sources et partition par dépôt non exécutés est toujours **à vérifier**. Un nombre brut supérieur à 200 ne valide pas le seuil de 200 train.

## Décisions utilisateur conservées

[FAIT] À l'étape 4 : comparer Llama 3.1 8B servi par l'application via Ollama et Qwen3-4B-Instruct-2507, sur les mêmes cas et avec les mêmes seuils. Aucun choix anticipé de modèle à fine-tuner. Révision Qwen prévue : `cdbee75f17c01a7cc42f958dc650907174af0554`. L'identité exacte des poids Llama servis, leur quantification, leur empreinte, ainsi que les estimations mémoire/latence sur le PC cible restent à documenter à cette étape. Aucune mesure de performance matérielle n'a été exécutée ici.

[FAIT] Le corpus synthétique historique est exclu, y compris de l'amorçage. L'anomalie de SHA256 de l'étape 0 est une limite à conserver au rapport final. Les règles actuelles 1.01 restent la baseline n°1 ; TF-IDF + régression logistique la n°2. Leur comparaison sur le test indépendant sera réservée à la campagne finale, sans réglage sur ce test.

[FAIT] **Changement de tâche 1.04** : l'existant constate des pass/fail contradictoires à conditions identiques ; la tâche demandée catégorise une cause d'instabilité à partir du code/contexte. Les labels binaires flaky/stable ne remplacent pas ces catégories.

## Synthèse des corpus inspectés

| Corpus | Taille publiée | Comptage effectué | Cible réellement établie | Licence des données | Position à cette étape |
| --- | --- | --- | --- | --- | --- |
| LogChunks 1.0.0 | 797 logs, 80 dépôts, 29 langages | 797 logs et 797 annotations ; 506 passages uniques après normalisation des fins de ligne | Texte décisif annoté humainement ; catégories de structure, pas familles d'échec | CC BY 4.0 dans la fiche Dataset Zenodo | [INTERPRÉTATION] Meilleure piste vérifiée pour l'extraction 1.01 ; admission complète encore à vérifier |
| GHALogs 1.0.0 | ~116k workflows, ~25k dépôts, ~513k runs, ~2,3M étapes | Métadonnées et documentation uniquement | Logs et résultats de jobs ; aucun gold de span/famille établi | CC BY-SA 4.0 dans la fiche Dataset Zenodo | [INTERPRÉTATION] Pas un corpus supervisé prêt pour la cible demandée |
| GitHub Actions : workflow_failure | 375 échecs / 260 projets | 375 lignes annotées / 260 noms de projets | Catégorie, sous-catégorie et cause humaines ; pas de span annoté établi | Aucune licence explicite trouvée dans l'arborescence inspectée | [INTERPRÉTATION] Non admis : droits et accès aux logs à clarifier |
| CI-Repair-Bench | 567 instances ; article : 103 dépôts, carte HF : 105 | Carte et métadonnées uniquement | `error_type`, logs, SHA fail/success ; origine exacte des labels non établie | Non déclarée dans la carte HF et non trouvée dans l'arborescence inspectée | [INTERPRÉTATION] Non admis |
| Loghub | Tailles variables par système ; HDFS_v1 : 11 175 629 lignes publiées | Pas de comptage des archives | Anomalies/parsing selon les sous-jeux, pas spans/familles CI | Usage recherche/ académique dans les conditions examinées | [INTERPRÉTATION] Hors cible 1.01 ; droits produit non établis |
| LRTS | 108 366 suites, 32 199 builds, 10 projets | Métadonnées et README uniquement | Résultats de tests et données de priorisation ; pas gold de passage/famille établi | Rapports Zenodo : CC BY 4.0 ; scripts GitHub : MIT | [INTERPRÉTATION] Ne résout pas la supervision 1.01 demandée |
| IDoFT | Source évolutive : ne pas utiliser un ancien total comme compte courant | Maven 8 075 / 481 URLs ; Gradle 1 029 / 96 ; Python 1 618 / 343 | Catégories de dépendance/reruns et contributions ; pas une annotation causale humaine uniforme | Aucune licence explicite trouvée dans l'arborescence inspectée | [INTERPRÉTATION] Non admis avant clarification des droits |
| FlakeFlagger | Étude décrite sur 24 projets et 10 000 reruns | Zenodo : 26 765 tests, 28 noms de projets, 828 flaky / 25 937 autres | Flaky/stable et comptes de reruns, pas catégories de cause | Données Zenodo : CC BY 4.0 ; code : BSD-3-Clause | [INTERPRÉTATION] Licence explicite, mais cible 1.04 absente des CSV examinés |
| iDFlakies | Article : 422 flaky / 82 projets, sur 683 projets investigués | Documentation et arborescence, pas recomptage des labels | OD/NOD par exécutions et permutations | Licence des données non établie ; aucune licence racine trouvée | [INTERPRÉTATION] Classification partielle, admission bloquée |
| FlakyCat, complément 1.04 | Réplication : 451 originaux ; article v1 : 343 sélectionnés | 451 chemins de tests originaux dans l'arborescence épinglée | Catégories de causes ; interprétation humaine des correctifs décrite par l'article | Aucune licence explicite trouvée dans l'arborescence inspectée | [INTERPRÉTATION] Cible pertinente, droits et provenance par fichier à clarifier |

[FAIT] Les nombres d'URLs IDoFT sont calculés séparément par CSV ; leur somme n'est pas un nombre de dépôts distincts. Les noms de projets FlakeFlagger ne sont pas automatiquement des identités de dépôt normalisées.

## 1.01 — Détails de provenance et de supervision

### LogChunks

[FAIT] [Fiche Dataset 1.0.0](https://zenodo.org/records/3632351), DOI `10.5281/zenodo.3632351` ; [archive directe](https://zenodo.org/records/3632351/files/LogChunks.zip?download=1). La licence **de cette archive de données**, déclarée par l'API Zenodo et archivée localement, est `cc-by-4.0`. Le MD5 calculé correspond au MD5 publié `aafa45079bdae44e340f4474ca5c4340`. Le SHA256 calculé est dans `supplement-v2/evidence.json` et le manifeste final.

[FAIT] [L'article des auteurs](https://azaidman.github.io/publications/brandtMSR2020.pdf) décrit une extraction manuelle par la première autrice, une étude inter-annotateurs et une vérification auprès de développeurs. Les XML contiennent `Log`, `Keywords`, `Category`, `Chunk`. Le texte `Chunk` est la cible disponible ; `Category` représente sa forme structurelle. Le fichier de validation des développeurs est présent ; il n'établit pas que chaque annotation a été confirmée par un développeur.

[FAIT] Contrôle local, sans création de spans d'entraînement : 80 XML, 797 annotations, 797 logs, 80 projets, 29 langages ; aucun doublon strict de contenu de log. Sans normalisation : 80 correspondances uniques, 6 multiples, 711 absentes. Après **CRLF→LF et CR→LF uniquement**, sur log et annotation : 506 uniques, 21 multiples, 270 absentes. Aucun nettoyage ANSI, aucune recherche approximative ni réparation de cible. Les catégories structurelles comptées sont 0:522, 1:179, 2:59, 3:17, 4:12, 5:4, 6:2, 7:2.

[INCONNU] Les 506 correspondances uniques constituent un contrôle partiel positif, pas 506 exemples complètement admissibles. Le mapping systématique build→commit SHA et la disponibilité des dépôts à ces SHA ne sont pas vérifiés. Les XML examinés ne fournissent pas directement un `commit_sha`. Les quasi-doublons, les fenêtres de prompt et une partition par dépôt n'ont pas été construits. Le nombre train final est **à vérifier**.

[INTERPRÉTATION] Retenir, sous validation, **l'extraction seule** pour 1.01. Aucun macro-F1 de famille ne serait justifié avec les catégories structurelles. Les 270 passages non alignés et les 21 occurrences multiples ne deviennent pas automatiquement des abstentions : un échec de prétraitement n'est pas une annotation d'ambiguïté du log.

### GitHub Actions publics

[FAIT] [GHALogs, archive 1.0.0](https://zenodo.org/records/10154920) déclare CC BY-SA 4.0. [Code et exemples épinglés](https://github.com/D2KLab/gha-dataset/tree/f1cc6685cb58585eb0c619ea01b06c25bb10e131). Le README publie les volumes du tableau ; l'archive de logs ~142 Go n'a pas été téléchargée. `CATEGORIES.md` classe des **commandes**, pas des causes de panne. Comptes filtrés, nombre de commits utilisables et disponibilité des sources : **à vérifier**.

[FAIT] [Workflow Failure, réplication épinglée](https://github.com/zhengly1/workflow_failure/tree/b1d2107c716368aeeec6648317fba23273f16f6a) et [annotations directes](https://github.com/zhengly1/workflow_failure/blob/b1d2107c716368aeeec6648317fba23273f16f6a/replication-labeling.xlsx). Le XLSX compte 375 jobs renseignés, 260 projets, 16 sous-catégories. Classes larges : Compilation 151, Testing 120, Environment/Configurations 48, Quality 44, GitHub Issues 12. Le README décrit une catégorisation manuelle ; le [papier](https://jiangnanpro.github.io/assets/pdf/3749371.pdf) décrit la double annotation. Les champs incluent job URL, projet, job, workflow, étape, cause, catégories ; aucun span de log n'est établi. Aucune licence trouvée dans la liste complète des fichiers inspectée. L'accès effectif aux vieux logs et aux SHA sources n'a pas été validé. Train exploitable : **à vérifier**.

[FAIT] [CI-Repair-Bench, article v1](https://arxiv.org/abs/2604.27148) ; [réplication épinglée](https://github.com/RabeyaMuna/CI-REPAIR-BENCH/tree/938310f45d5b76dfed56e2cfd7be344aed5b3de1) ; [carte des données épinglée](https://huggingface.co/datasets/ci-benchmark-user/ci-repair-bench/blob/8cf0d4cce6f31995f6e1cf141937fc6e516572b8/README.md). La carte donne `logs`, `error_type`, `sha_fail`, `sha_success`, workflow et diff. L'article annonce 103 dépôts, la carte 105 : divergence conservée. Parquet non téléchargé ; pas de compte filtré. Licence des données, méthode exacte d'attribution de `error_type`, absence de labels LLM et existence des sources pour tous les SHA : **à vérifier**. La licence du papier ne suffit pas à autoriser les données.

[INTERPRÉTATION] Les logs publics bruts et les conclusions GitHub success/failure ne fournissent pas, à eux seuls, des passages décisifs ou une taxonomie causale validée. Ne pas fabriquer ces cibles. Pour une future classification de familles, les règles existantes pourront être évaluées uniquement si un gold indépendant et une correspondance de taxonomies validée existent.

### Loghub et LRTS

[FAIT] [Loghub épinglé](https://github.com/logpai/loghub/tree/dd61d0952749ee7963bde24220d1be5ede023033). Les conditions de données consultées autorisent recherche/usage académique ; elles ne sont pas assimilées à une licence permissive générale pour l'application. Les sous-jeux portent sur des systèmes tels que HDFS et leurs annotations d'anomalie/parsing. Aucune cible CI demandée n'a été établie ; les archives n'ont pas été comptées.

[FAIT] [LRTS épinglé](https://github.com/lrtsuser/LRTS/tree/2c1b68e9b1d4ec6c4f304869e36af2e3168da889), [rapports originaux, DOI 15603448](https://zenodo.org/records/15603448). Le README publie les comptes du tableau. L'API de cette archive Dataset déclare CC BY 4.0 ; le MIT du dépôt concerne les scripts et ne remplace pas cette déclaration. Le jeu traite les résultats de suites longues, changements et priorisation ; ni span ni famille indépendante établis. Le lien Drive des données traitées n'a pas été téléchargé et sa licence propre n'est pas établie. Comptes exploitables : **à vérifier**.

## 1.04 — Détails de catégories, code et licences

### IDoFT

[FAIT] Révision vérifiée `4903dc9233eead4e4191c66f9ed0b14eea091052`. Sources directes : [Maven](https://github.com/TestingResearchIllinois/idoft/blob/4903dc9233eead4e4191c66f9ed0b14eea091052/pr-data.csv), [Gradle](https://github.com/TestingResearchIllinois/idoft/blob/4903dc9233eead4e4191c66f9ed0b14eea091052/gr-data.csv), [Python](https://github.com/TestingResearchIllinois/idoft/blob/4903dc9233eead4e4191c66f9ed0b14eea091052/py-data.csv), [définition des champs](https://github.com/TestingResearchIllinois/idoft/blob/4903dc9233eead4e4191c66f9ed0b14eea091052/readme.md). Données : URL projet, SHA détecté, module Java, test qualifié/chemin pytest, catégorie, statut, PR, notes. La procédure accepte des contributions et des catégories associées à différents détecteurs ; elle n'impose pas une annotation causale humaine uniforme. Un statut Accepted concerne un correctif, pas une garantie générale sur chaque label.

[FAIT] Comptes de métadonnées exécutés :

| Fichier | Lignes | URLs projet | SHA hexadécimal 40 caractères | Catégorie vide |
| --- | ---: | ---: | ---: | ---: |
| Maven | 8 075 | 481 | 8 075 | 0 |
| Gradle | 1 029 | 96 | 1 029 | 0 |
| Python | 1 618 | 343 | 1 611 | 39 |

[FAIT] Maven, principaux labels **exacts**, sans fusion : ID 5 191 ; OD 1 074 ; NOD 664 ; OD-Vic 470 ; NIO 198 ; UD 158 ; TD 129. Les 39 valeurs distinctes incluent des combinaisons multilabels. Gradle : ID 603, ID-HtF 321, OD 53, NOD 36, OD-Vic 9, NIO 4, OD-Brit 2, ID-HtF;OSD 1. Python : OD-Vic 804, OD-Brit 322, NOD 235, NIO 160, OD 54, ID 3, UD 1, vide 39. Toutes les répartitions, statuts de dépôts supprimés et champs manquants sont archivés dans `evidence.json`.

[FAIT] Disponibilité au SHA : échantillon diagnostic déterministe, première ligne de chaque CSV, jamais sélection d'un futur test. Les arborescences et les fichiers suivants ont été récupérés :

| Dépôt | SHA fourni et consulté | Fichier accessible |
| --- | --- | --- |
| abel533/Mapper | `1764748eedb2f320a0d1c43cb4f928c4ccb1f2f5` | `core/src/test/java/tk/mybatis/mapper/annotation/IdTest.java` |
| aadnk/ProtocolLib | `e77ed96957f0479f68f93a6ac685bdc2e54d279d` | `src/test/java/com/comphenix/protocol/events/PacketContainerTest.java` |
| abeelen/nikamap | `d39c488c89bf5d90fffe3c05580fc13551522ee5` | `nikamap/tests/test_nikamap.py` |

[INCONNU] Trois fichiers accessibles ne valident pas tous les dépôts/tests, leurs licences de code ou leur reproductibilité. Aucun test n'a été exécuté. Aucune licence racine ou déclaration explicite des droits sur les données n'a été trouvée dans le snapshot IDoFT. Train exploitable après contrôle complet : **à vérifier** ; aucune admission ni partition effectuée.

[INTERPRÉTATION] Les labels ID/OD/NIO… peuvent soutenir une classification de dépendance, pas une taxonomie de causes plus détaillée inventée. NOD et UD ne deviennent pas automatiquement des cibles d'abstention. Les labels manquants seront exclus ; les cas multilabels demandent une règle validée avant construction.

### FlakeFlagger

[FAIT] [Données Zenodo 0.1.0](https://zenodo.org/records/4450723), [résultats directs](https://zenodo.org/records/4450723/files/test_results.csv?download=1), [projets et révisions](https://zenodo.org/records/4450723/files/Project_Info.csv?download=1). Licence Dataset vérifiée par API : CC BY 4.0. [Code épinglé](https://github.com/AlshammariA/FlakeFlagger/tree/2fcbafc4713abbcc452bee07aa9681c7c8ccb707) : BSD-3-Clause.

[FAIT] Les comptes Zenodo sont 26 765 lignes / 28 noms de projets, dont 828 flaky et 25 937 non marqués flaky. Le CSV GitHub épinglé diffère : 22 245 lignes / 24 projets, 811 flaky / 21 434 autres. Ces variantes ne sont pas mélangées. `Project_Info.csv` donne 24 projets : 18 SHA complets et 6 abrégés. L'association des 28 noms de résultats aux 24 révisions, la résolution des SHA abrégés et l'accès aux sources sont **à vérifier**. L'essai au chemin GitHub supposé `test-rerun-scripts/Project_Info.csv` a retourné 404 ; la source correcte consultée est Zenodo.

[FAIT] Les champs observés sont Project, Test, IsFlaky, comptes de pass/fail, premiers IDs de runs et nombre d'exceptions distinctes. Les labels résultent de reruns, sans cible de **catégorie de cause** dans ces CSV. L'absence de contradiction observée ne démontre pas la stabilité universelle. Aucun exemple admissible de cause ne peut être déduit du simple label binaire.

### iDFlakies et FlakyCat

[FAIT] [iDFlakies épinglé](https://github.com/UT-SE-Research/iDFlakies/tree/d9474c664fb3f1215763dc9ac7336c81520f20dd), [dataset officiel](https://sites.google.com/view/flakytestdataset/), [article des auteurs](https://sites.utexas.edu/august/files/2020/08/ICST2019-flaky.pdf). L'article publie 422 tests dans 82 projets avec flakiness, sur 683 projets investigués ; 50,5 % OD, 49,5 % NOD, labels issus des runs observés. Le site donne CSV de sujets avec URLs/SHA, ordres pass/fail et archives de résultats. Ces archives n'ont pas été téléchargées ni leurs labels recomptés. Licence des données et accès exhaustif aux sources à SHA épinglé : **à vérifier**. L'absence de licence racine n'autorise pas à présumer des droits.

[FAIT] [FlakyCat épinglé](https://github.com/Amal-AK/FLAKYCAT/tree/43a99748ada4552ea28ba0b657c41c58004bf0a4) : 451 chemins de fichiers originaux comptés dans `data/test_files_v0`, conformément au README. Le [papier v1](https://arxiv.org/html/2208.14799v1) décrit une interprétation des messages de correctifs et une sélection de 343 tests pour ses expériences. Ce sont des périmètres différents ; 343 n'est pas notre train.

[FAIT] Comptes des noms de catégories après suppression des espaces périphériques et uniformisation de casse, **sans fusion sémantique** : async wait 125, test order dependency 103, unordered collections 51, concurrency 48, time 42, network 31, randomness 17, test case timeout 14, resource leak 10, floating point operations 3, too restrictive range 3, platform dependency 2, i_o 2. Les noms de fichiers contiennent `@Category` : les transmettre au modèle serait une fuite directe. Les variantes augmentées sont exclues de la piste envisagée.

[INCONNU] FlakyCat : licence des données non trouvée ; nombre de dépôts canoniques, mapping fichier→dépôt/SHA original, doublons et accessibilité exhaustive des sources à vérifier. Le classeur d'informations existe dans l'arborescence mais n'a pas été audité. Aucun compte train exploitable annoncé.

## Seuil, abstention et blocages avant construction

[FAIT] Le seuil de **200 train exploitables par profil n'est établi pour aucun profil**. Aucun train n'a été constitué : ce n'est pas un compte de zéro train exploitable. LogChunks dispose de 506 passages alignés de manière unique au contrôle partiel ; FlakeFlagger ne fournit aucune catégorie de cause dans les deux CSV de résultats inspectés. Aucun label manquant n'a été fabriqué.

[INCONNU] Aucun ensemble de cas réellement ambigus avec une annotation indépendante d'abstention n'a été admis pour ces tâches. Une catégorie inconnue, un log manquant, un SHA manquant ou un échec d'alignement ne constitue pas automatiquement une cible abstain. La qualité de l'abstention ne pourra pas être affirmée sans données appropriées.

[INTERPRÉTATION] Proposition soumise à validation : poursuivre l'admission **LogChunks pour l'extraction uniquement**, en vérifiant le mapping aux commits et les données restantes avant construction ; maintenir 1.04 en attente d'une licence explicite et de la provenance des catégories (IDoFT/FlakyCat). Aucun choix d'arrêt ou de statut exploratoire n'est pris à la place de l'utilisateur.

[FAIT] Si le contrôle complet puis la partition par projet donnent moins de 200 train pour un profil, les options à soumettre seront : **exploratoire avec seuil abaissé explicitement**, ou **arrêt de ce profil**. Abaisser le seuil ne résout ni une licence absente ni une cible absente. Aucun corpus synthétique de substitution n'est autorisé.

[FAIT] Ce qui manque précisément : droits de données explicites pour IDoFT/iDFlakies/FlakyCat et workflow_failure ; méthode des labels et licence pour CI-Repair-Bench ; vérification build→SHA LogChunks ; sources et licences aux SHA des exemples finalement envisagés ; déduplication puis partition par dépôt ; cas d'abstention indépendamment justifiés. Aucun token n'a été nécessaire pour les vérifications publiques effectuées. Un token GitHub pourrait être nécessaire à une récupération exhaustive soumise aux quotas ; il n'est pas demandé à cette étape. Aucun accès Kaggle nécessaire ou testé ici.

[INTERPRÉTATION] Limites futures : contamination possible des corpus publics dans le pré-entraînement ; labels OD/NOD partiels ; classes rares et déséquilibrées ; dépôts supprimés/renommés ; corrélation intra-projet ; différences de quantification/backend entre modèles. Les intervalles devront tenir compte des groupes de dépôt et ne pas masquer ces limites.

## Reproduction et arrêt

[FAIT] Outils utilisés : Python déjà installé, bibliothèque standard uniquement ; version exacte consignée dans `audit-environment.json`. Les deux scripts réseau archivent les réponses et leurs SHA256. Le script de comptage ne produit que des comptes et diagnostics, pas des exemples SFT.

```powershell
python -m training_kaggle.verify_profiles_101_104_datasets --out artifacts/verification-101-104-reproduction --lock artifacts/finetuning-101-104-step1-20261013/evidence.json
python -m training_kaggle.verify_profiles_101_104_supplement --evidence artifacts/verification-101-104-reproduction/evidence.json --out artifacts/verification-101-104-reproduction/supplement-v2 --lock artifacts/finetuning-101-104-step1-20261013/supplement-v2/evidence.json
python -m training_kaggle.count_profiles_101_104_sources --root artifacts/verification-101-104-reproduction --output-name counts-final.json
```

[FAIT] Utiliser un dossier de sortie nouveau. Les commits GitHub/HF des fichiers étudiés sont épinglés par les fichiers lock ; les métadonnées descriptives actuelles de l'hébergement peuvent évoluer. Pour reproduire les seuls comptes sans réseau, recopier les snapshots vérifiés dans un dossier nouveau puis utiliser le troisième script.

[FAIT] Incident de vérification conservé : le premier inspecteur XML a rencontré les fichiers de métadonnées macOS `._*.xml` de l'archive. Le contrôle a été corrigé pour les exclure de l'inventaire utile ; l'archive originale est intacte et le premier dossier partiel est conservé. Les comptes finaux 797 excluent également les fichiers de dossier comme `.DS_Store`. Aucun contenu annoté n'a été réparé.

[FAIT] Livrables : ce rapport, snapshots publics et journaux d'URLs dans les deux evidence.json, `counts-final.json`, environnement, scripts de vérification et `manifest.json`. **Arrêt après l'étape 1 ; aucune étape 2 lancée.**
