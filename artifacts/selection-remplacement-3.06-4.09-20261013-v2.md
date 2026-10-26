# Remplacements de 3.06 et 4.09 — analyse révisée du 13 octobre 2026

[INTERPRÉTATION] Deux pistes méritent un audit de données : **1.08 — recommandation de correction**, limitée à une extension de correction de code testable, puis **3.02 — prédiction de défauts par module**, à condition de retrouver les sources correspondant aux labels. **Aucune des deux n'est aujourd'hui admise pour un entraînement** : des points éliminatoires restent inconnus. Réserve conditionnelle : **1.09 — classement de commits suspects**. Je ne peux pas fournir honnêtement deux remplacements déjà validés par tous les critères.

## Périmètre et preuves locales

[FAIT] `delivery_agents/catalog.py`, lignes 53–56, applique les remplacements `1.03 → 1.07`, `3.01 → 3.05`, `3.02 → 3.06`, `4.01 → 4.09`. Après cette transformation, les 15 backups actuels sont : **1.03, 1.08, 1.09, 2.04, 2.06, 2.07, 2.09, 2.11, 2.14, 3.01, 3.02, 3.12, 4.01, 4.05, 4.10**. L'ancien `model_workflow/profiles-v21/manifest.json` décrit la sélection historique ; il ne suffit pas à déterminer la sélection actuelle.

[FAIT] Les contrats ont été lus dans le catalogue et dans `docs/ideas31/BO1.md` et `BO3.md`. `training_kaggle/selected-campaign-registry-real-v3-20261012.json` distingue les corpus admis des autres profils, dont plusieurs portent `data: null`. Le registre historique n'est pas une vérification actuelle du succès des kernels.

[FAIT] La précision de l'utilisateur retire 1.07, 3.05, 4.03 et 4.04 du périmètre des nouveaux fine-tunings. Les douze IDs encore cités sont 1.01, 1.02, 1.04, 2.01, 2.02, 2.03, 2.08, 3.03, 3.04, 3.06, 4.02 et 4.09. Ce document étudie les remplacements des deux derniers profils abandonnés concernés, sans modifier leur registre ni les dix autres profils.

[FAIT] Le rapport demandé existe déjà. Il est préservé sous `selection-remplacement-3.06-4.09-20261013.md`, SHA256 `e6838c2f33f0ac513cc8e790be1c0625802e214c8d4e06b47e430dedce95b0f3`. Cette nouvelle analyse est écrite dans un fichier distinct conformément à l'interdiction de modifier les fichiers existants. Le SHA256 du catalogue lu est `88da31d2a7c9c7b805e8b30c98bc907ddc9e3f05337c5573bbd13a3ef7878d73`.

[INTERPRÉTATION] Le rapport précédent confondait une baseline approximative avec un calcul exact. TF-IDF, le classement heuristique, Kaplan–Meier et la régression logistique ne produisent pas automatiquement la bonne réponse sémantique ou le véritable résultat futur. Leur existence ne suffit donc pas à rejeter A. À l'inverse, l'application d'une politique fournie ou le parcours d'un graphe explicite peuvent produire exactement la cible de leur contrat.

## Application du test éliminatoire

[INTERPRÉTATION] A et B évaluent la cible et l'entrée du **contrat**, pas le nom commercial du profil. C exige une provenance non LLM et une licence applicable aux données utilisées, pas seulement au code de collecte. D exige des métriques et une séparation par dépôt/projet, avec information disponible à l'instant de décision. Un test sur un résultat déjà fourni dans l'entrée est invalide.

[INCONNU] Aucun corpus n'a été téléchargé, filtré, construit ou partitionné ici. Les effectifs après filtrage et les effectifs train/val/test propres au projet restent inconnus. Un total publié supérieur à 200 n'est pas une preuve de 200 exemples train admissibles. Un point « ? » suspend l'admission ; un NON rejette l'idée dans le périmètre indiqué.

[INTERPRÉTATION] Notes : fiabilité des données / rapidité / mesurabilité / valeur produit, chacune sur 5, total **sur 20**. Elles classent les pistes et ne remplacent aucun contrôle éliminatoire. « Retenue pour audit » signifie à vérifier, jamais autorisée à entraîner.

| Backup actuel | A | B | C | D | Verdict et raison | Notes F/R/M/V | Total |
|---|---|---|---|---|---|---|---:|
| 1.03 Prédiction MTTR | OUI | ? | ? | ? | Rejetée pour lancement : durée réelle disponible, mais texte à l'ouverture et censure non vérifiés. | 2/2/4/3 | 11 |
| 1.08 Recommandation de correction | OUI | OUI | ? | OUI pour code testable | Retenue pour audit : SWE-bench existe ; extension code et licences des contenus à valider. | 3/2/5/5 | 15 |
| 1.09 Commit suspect | OUI pour ranking | OUI | ? | ? | Réserve : oracle humain publié, mais seulement 129 cas avec ticket et licence des données non établie. | 3/2/4/4 | 13 |
| 2.04 Seuil d'approbation | NON | NON | — | Exact par politique | Rejetée : appliquer les seuils fournis n'est pas une tâche d'apprentissage. | 0/5/5/2 | 12 |
| 2.06 Succès d'un rollback | OUI | ? | ? | ? | Rejetée pour lancement : aucun corpus vérifié de rollbacks et restaurations effectivement mesurées. | 0/1/3/4 | 8 |
| 2.07 Simulation à blanc | NON | NON | — | Exact sur l'état | Rejetée : le contrat applique des changements déclaratifs et vérifie des assertions. | 0/5/5/3 | 13 |
| 2.09 Garde-fous de politique | NON | NON | — | Exact par politique | Rejetée : la décision de politique doit rester un contrôle déterministe. | 0/5/5/4 | 14 |
| 2.11 Apprentissage des choix humains | OUI si préférence future | ? | ? | ? | Rejetée pour lancement : absence de préférences DevOps publiques avec contexte et résultats vérifiés. | 0/1/3/3 | 7 |
| 2.14 Journal d'audit | NON | NON | — | Exact sur la chaîne | Rejetée : append et vérification de chaîne ne nécessitent pas un LLM. | 0/5/5/3 | 13 |
| 3.01 Risque pré-déploiement | OUI | OUI si diff | ? | ? | Rejetée pour lancement : données CI ne constituent pas des incidents attribués à une release exposée. | 1/1/4/5 | 11 |
| 3.02 Défauts par module | OUI | ? | OUI pour métriques BugHunter ; ? pour code | OUI en principe | Retenue pour audit : dataset licencié et labels publiés ; code aux bons snapshots et cible temporelle à vérifier. | 3/2/5/5 | 15 |
| 3.12 Préparation rollback | NON | NON | — | Exact sur les contrôles | Rejetée : agrégation de contrôles frais pour un contexte exact. | 0/5/5/3 | 13 |
| 4.01 Prévision de délai | OUI | NON dans le contrat actuel | ? | OUI en principe | Rejetée : historiques numériques et DAG, sans besoin démontré d'interprétation textuelle. | 2/3/4/4 | 13 |
| 4.05 Dépassement SLA | OUI pour résultat futur | NON dans le contrat actuel | ? | OUI en principe | Rejetée : forecasting numérique ; pas de labels SLA contractuels publics vérifiés. | 1/2/4/4 | 11 |
| 4.10 Cartographie d'impact | NON | NON | — | Exact sur le graphe | Rejetée : ressources et propriétaires atteignables déjà calculables. | 0/5/5/3 | 13 |

## Grille détaillée des pistes non triviales

### 1.08 — Recommandation de correction

[FAIT] Le contrat local recommande des procédures historiques sourcées ; `docs/ideas31/BO1.md` prévoit une extension LLM de patch, mais dit de la reporter au MVP. **SWE-bench évalue des corrections de code, pas l'applicabilité des runbooks de production.** Sa fiche officielle indique 19 008 train, 225 dev et 2 294 test ; les cibles sont des patches de PR associés aux issues et à des tests. [Fiche du dataset](https://huggingface.co/datasets/princeton-nlp/SWE-bench/raw/main/README.md).

[FAIT] Le dépôt du harness est sous MIT. Cela ne prouve pas que tous les textes, patches et sources des projets sont sous MIT. [Licence du harness](https://github.com/SWE-bench/SWE-bench/blob/main/LICENSE).

[INCONNU] Licences des contenus par dépôt, effectifs après séparation par dépôt et filtrage des contextes, reproductibilité locale des tests : non vérifiés. Seuil 200 train non confirmé. Les partitions natives ne seront pas présumées disjointes par dépôt ; il faudra les réorganiser et publier les nouveaux comptes. Ni Verified ni un autre test ne doit être recyclé pour combler un train insuffisant.

[INTERPRÉTATION] Baselines : base sans fine-tuning avec mêmes extraits, récupération BM25 de corrections historiques admissibles, éventuellement patch vide. Mesure principale : fraction de problèmes résolus par tests, avec conservation des tests auparavant passants ; conformité JSON et citations séparées. Exact-match du patch est insuffisant car plusieurs réparations peuvent être correctes.

[INTERPRÉTATION] Faisabilité : adaptation 1.5B LoRA plausible sur des contextes bornés ; capacité à résoudre ces issues non démontrée. Préparation estimée **3–10 jours** avec environnements de test ; entraînement pilote **2–8 h** pour un sous-ensemble audité de 1 000–5 000 exemples, 1–2 époques. Temps non mesurés, reproduction des tests non comprise dans le temps GPU. Risques : contamination, patches trop longs, dépendances anciennes, fuite depuis solution/hints futurs, filtrage favorisant les bugs faciles.

[INTERPRÉTATION] Valeur : brouillon de correction dans une PR ou un incident de code, toujours testé et revu. L'extension de contrat doit être validée ; ce dataset ne valide pas les remédiations runtime de BO2.

### 3.02 — Prédiction de défauts par module

[FAIT] **BugHunter v2**, DOI `10.17632/8tx7kjbkg4.2`, publie une licence **CC BY 4.0**. Les cibles viennent de l'analyse d'éléments buggy/corrigés, pas d'annotations LLM. [Dépôt officiel Mendeley](https://data.mendeley.com/datasets/8tx7kjbkg4/2). L'article rapporte 15 projets, 70 088 entrées fichier, 84 562 classe et 159 078 méthode ; ces granularités ne doivent pas être additionnées comme exemples indépendants. [Article des auteurs, tableau 14](https://publicatio.bibl.u-szeged.hu/21616/1/1-s2.0-S0164121220301436-main1.pdf).

[FAIT] Les entrées publiées sont des métriques. Le catalogue demande un risque par module-change ; un état buggy/corrigé n'est pas automatiquement un défaut futur dans un horizon défini. **ApacheJIT**, alternative commit-level, annonce 106 674 commits : 28 239 buggy, 78 435 clean. Ce n'est pas un label module-level. [Article ApacheJIT](https://arxiv.org/abs/2203.00101).

[INCONNU] Correspondance BugHunter entre chaque ligne, SHA et code antérieur, licences des extraits source et nombres par partition après regroupement : à vérifier. B ne passe que si du code ou un diff réel, disponible à la décision, accompagne les métriques. Avec le CSV numérique seul, B échoue : entraîner un LLM serait injustifié. Pour ApacheJIT, la licence des données n'a pas été établie par les pages consultées ; ni licence Apache du projet source ni licence de l'article ne la remplacent.

[INTERPRÉTATION] Partition proposée : dépôts disjoints, toutes les versions et paires buggy/fixed d'un élément regroupées, doublons de code contrôlés. Ne jamais transformer l'état fixed en exemple clean anticipatif sans justification temporelle. Effectifs train/val/test inconnus ; 200 train non garanti malgré le volume brut.

[INTERPRÉTATION] Baselines : churn/taille seuls, régression logistique, arbres boostés et base Qwen sans adaptation. Métriques : PR-AUC, macro-F1, matrice de confusion, rappel à budget fixe d'inspection ; calibration si une probabilité est revendiquée. Risques : labels automatiques faibles, déséquilibre, code du futur, versions dupliquées, ancien Java. Valeur : prioriser revue et tests, jamais certifier l'absence de défaut.

[INTERPRÉTATION] Préparation estimée **3–7 jours** si les correspondances source existent ; impossible à chiffrer si elles doivent être reconstruites. Pilote 1.5B **1–6 h**, conditionné à 1 000–5 000 exemples bornés et au smoke test mémoire. Aucune mesure de faisabilité GPU exécutée.

### 1.09 — Réserve : classement de commits suspects

[FAIT] Le package ICSE 2021 publie 1 930 cas, dont 1 115 filtrés par langage et **129 avec issues**. Les liens aux commits introduisant les bugs sont informés par les développeurs. [Package des auteurs](https://github.com/grosa1/icse2021-szz-replication-package). Son README précise les champs du correctif et les références aux commits ; ces références ne doivent pas entrer dans le prompt.

[FAIT] L'outil PySZZ est GPL-3.0, ce qui ne suffit pas à licencier le dataset du package séparé. [Dépôt PySZZ](https://github.com/grosa1/pyszz). Autre source : Mozilla publie 11 991 liens complets sous MPL-2.0, mais centrés sur `mozilla-central` ; un seul dépôt ne permet pas trois partitions par dépôt. [Dataset Mozilla](https://github.com/mozilla/regressors-regressions-dataset).

[INCONNU] Licence spécifique de l'oracle ICSE et effectif de cas ayant des symptômes admissibles indépendants du futur correctif : non vérifiés. **Le sous-ensemble de 129 issues ne peut pas fournir 200 train**, avant même la partition. Utiliser les 1 115 cas requiert des entrées supplémentaires réellement disponibles avant le fix ; elles ne seront ni inventées ni remplacées par le diff du correctif.

[INTERPRÉTATION] A passe seulement pour prioriser l'investigation avant reproduction. Avec un oracle stable et une plage appropriée, `git bisect` peut identifier la transition : le LLM n'a alors de valeur que s'il réduit le coût d'investigation, pas s'il imite bisect. [Documentation officielle Git](https://git-scm.com/docs/git-bisect).

[INTERPRÉTATION] Baselines : récence, chevauchement de fichiers, BM25 des messages ; SZZ comme comparateur séparé utilisant un correctif, donc pas une baseline au même instant d'information. Métriques : MRR/Recall@k, builds et temps jusqu'à reproduction. Préparation **4–10 jours**, pilote LoRA **1–6 h** si les contrôles passent. Risques : liens déclaratifs non causaux, merges, messages révélant la cible, symptômes absents, licences multiples. Valeur : liste de commits à vérifier sans accusation ni causalité affirmée.

### 1.03 — Prédiction du temps de restauration

[FAIT] La fiche APProjects déclare **15 172 incidents / 598 fournisseurs**, une licence CC BY 4.0 et des durées issues d'horodatages de pages publiques. Une seule partition `train` est affichée. [Fiche de l'éditeur](https://huggingface.co/datasets/APProjects/saas-vendor-outage-duration-incident-resolution-time-mttr). Le viewer contient des titres préfixés `RESOLVED`, montrant que le titre final ne doit pas être supposé connu à l'ouverture.

[INCONNU] Provenance auditée incident par incident, droits sur les textes collectés, snapshots initiaux et conservation des incidents censurés : non vérifiés. Les effectifs exploitables et train/val/test restent inconnus ; 200 train non confirmé. Calculer la durée passée est exact ; prédire la durée inconnue à l'ouverture ne l'est pas.

[INTERPRÉTATION] Baselines : médiane historique, Kaplan–Meier/AFT, TF-IDF du texte initial plus régression. Métriques : MAE log-durée, perte quantile et couverture des intervalles ; métriques de survie si censure. Split par fournisseur/organisation et périodes, après validation du texte à l'instant de décision. Risques : biais des incidents publiés/résolus, titres réécrits, restauration déclarée différente du retour réel au service. Valeur : estimation prudente pour l'opérateur ; pas un diagnostic. Préparation **3–7 jours**, pilote LoRA **1–4 h**, sans nécessité d'un LLM démontrée et sans mesure exécutée.

### 2.06 — Succès d'un rollback

[INCONNU] Aucun dataset public correspondant exactement à des rollbacks tentés avec contexte antérieur et santé restaurée n'a été vérifié dans cette analyse. Licence, taille, partitions et seuil 200 train inconnus. Les labels `failed/passed` d'un build ne sont pas des résultats de rollback. Un texte de postmortem sans résultat vérifiable n'est pas admis comme label.

[INTERPRÉTATION] Baselines : fréquence contextualisée et logistique ; métriques PR-AUC, coût des faux succès, calibration. B demanderait logs/diffs/contextes ambigus plutôt que le vecteur numérique seul. Valeur produit élevée mais biais de sélection sévère : seuls les rollbacks choisis sont observés. Préparation et entraînement **non estimables sans données** ; compatibilité LoRA seule n'établit pas faisabilité.

### 2.11 — Apprentissage des choix humains

[INCONNU] Aucun corpus public vérifié de choix d'opérateurs DevOps, avec candidats présentés, contexte et résultat, n'est identifié. Taille, licence, partitions et 200 train inconnus. Un dataset générique de préférences de chat n'est pas une substitution admise.

[INTERPRÉTATION] La préférence future pourrait nécessiter un modèle ; agréger exactement les votes passés n'en nécessite pas. Baselines : fréquence par contexte/logistique ; métriques accord avec préférence réservée, gain produit vérifié séparément. B exigerait motifs textuels humains. Risques : imitation d'erreurs, biais de présentation, personne/dépôt traversant les partitions, acceptation confondue avec efficacité. Valeur : personnalisation assistée ; temps de préparation/train non estimables sans corpus.

### 3.01 — Risque pré-déploiement

[FAIT] Le contrat local cible un incident après déploiement, attribué à une release exposée. TravisTorrent documente des jobs CI et leur historique ; cela ne donne pas cette cible. [Schéma officiel TravisTorrent](https://testroots.github.io/travistorrent-site/page_dataformat/).

[INCONNU] Aucun corpus de releases, exposition et incidents attribués n'a été vérifié. Taille, licence adaptée à ce corpus, partitions et 200 train inconnus. Impossible de substituer détection de défauts ou échec CI sans changer la tâche.

[INTERPRÉTATION] Baselines : taux historique/logistique/arbres ; métriques PR-AUC, rappel sous budget de blocage, calibration, coût des faux blocages. Diffs apporteraient B. Risques : labels tardifs, releases bloquées non observées, attribution confondue, artefacts partagés. Valeur élevée pour une décision preflight encadrée. Temps préparation/train non estimables sans labels adéquats.

### 4.01 et 4.05 — Prévision de délai et risque SLA

[FAIT] TravisTorrent existe comme archive de CI ; la publication initiale décrit **691 184 builds / 1 359 projets**, des comptes attachés à cette version et non à tous les dumps ultérieurs. [Publication des auteurs](https://pure.tudelft.nl/ws/portalfiles/portal/21809391/bellerMSR2017miningchallenge.pdf). L'accès Figshare essayé a retourné une erreur via l'outil web ; les fichiers de cette archive n'ont pas été vérifiés.

[INCONNU] Effectifs exploitables par projet, licences de l'archive et disponibilité des historiques à chaque décision restent à contrôler. Train/val/test et 200 train non établis. Pour 4.05, les échéances SLA réelles ne sont pas vérifiées ; choisir un SLA arbitraire ne répondrait pas au besoin de labels fiables du produit.

[INTERPRÉTATION] 4.01 : baseline médiane par contexte et forecast DAG ; MAE/quantile/coverage des délais futurs. 4.05 : fréquence historique et distribution des délais ; Brier/PR-AUC/calibration des dépassements. Leurs entrées actuelles sont numériques et structurées, donc **B échoue**, même si A passe pour un résultat futur. Ajouter du texte uniquement pour justifier un LLM ne constitue pas une preuve de besoin. Préparation numérique estimée **2–5 jours** si archive accessible ; entraînement LLM non recommandé, temps GPU non proposé. Risques : changements de CI, erreurs de regroupement jobs/builds, information post-run, censures et annulations. Valeur produit : prévision et alertes, à traiter d'abord par statistiques.

## Grille des backups éliminés par un calcul exact

[INTERPRÉTATION] Pour les six lignes suivantes, le contrat actuel utilise des entrées structurées et une cible exacte. A et B échouent. Les datasets, licences, partitions et effectifs exploitables sont **non recherchés pour une admission**, et ne sont pas déclarés inexistants. Le seuil 200 train est non établi ; un fine-tuning Kaggle est sans justification pour cette cible. Préparation corpus et temps d'entraînement : sans objet. Ce sont des fonctionnalités produit utiles, pas des remplacements ML recevables.

| ID | Entrée / outil exact constituant la baseline | Mesure objective de la fonction | Valeur produit et risques |
|---|---|---|---|
| 2.04 | Contexte d'action et politique explicite ; évaluateur de seuils | Accord avec la politique, refus sur donnée manquante | Revue humaine au bon seuil ; politique obsolète ou incomplète |
| 2.07 | Copie de configuration, changements et assertions | Assertions réellement exécutées, diff exact | Prévisualisation ; ne prédit pas la santé runtime |
| 2.09 | Action, environnements et paramètres autorisés | Violations refusées, aucune autorisation hors politique | Barrière d'exécution ; règles incomplètes |
| 2.14 | Événement et chaîne de hashes | Intégrité de chaîne, ordre et redaction | Traçabilité ; chaîne valide ne signifie pas événement vrai |
| 3.12 | Contrôles datés, contexte cible et fraîcheur | États readiness exacts sur contrôles | Préparation rollback ; readiness ne prédit pas son succès |
| 4.10 | Graphe déclaré, ressources et owners | Exactitude des ensembles atteignables | Orientation des équipes ; impact potentiel distinct d'impact observé |

## Recommandation classée et plans de données — non exécutés

[INTERPRÉTATION] **1.08 en premier**, pour son besoin explicite d'interpréter issue et code et sa mesure par exécution. Remplacement proposé de 4.09. Cette recommandation demande l'accord sur l'extension « correction de code testable » : aucun dataset vérifié n'est proposé ici pour entraîner la recommandation de runbooks du contrat actuel.

1. [INTERPRÉTATION] Épingler la version SWE-bench, ses métadonnées et les licences applicables à chaque contenu ; exclure les contenus non admissibles.
2. [INTERPRÉTATION] Réserver des dépôts entiers pour val et test ; compter les exemples restants, stop si train < 200.
3. [INTERPRÉTATION] Input : issue et code antérieur récupéré sans oracle ; target : patch humain de PR, jamais une explication inventée.
4. [INTERPRÉTATION] Valider les tests en sandbox avant LoRA, conserver les environnements et erreurs, mesurer les longueurs sans coupe cachée.
5. [INTERPRÉTATION] Comparer base et LoRA sur problèmes résolus ; refuser le déploiement si aucun gain fiable ou si la reproduction est insuffisante.

[INTERPRÉTATION] **3.02 en deuxième**, remplacement proposé de 3.06. L'audit doit prouver B et l'instant de disponibilité des inputs ; avec les seules métriques tabulaires, ce remplacement est rejeté pour un LLM et doit rester un modèle classique.

1. [INTERPRÉTATION] Épingler BugHunter v2, vérifier licences et correspondances élément–révision–source, sans labels générés.
2. [INTERPRÉTATION] Séparer les projets et regrouper versions/paires liées ; publier les comptes réels et stop si train < 200.
3. [INTERPRÉTATION] Input : code antérieur et faits autorisés ; target : label publié, déclaré faible, sans diff du correctif dans l'entrée.
4. [INTERPRÉTATION] Clarifier état défectueux versus défaut futur ; si la cible module-change n'est pas reconstructible, ne pas la simuler.
5. [INTERPRÉTATION] Comparer LoRA, base Qwen, churn et modèle tabulaire à budget de revue fixe ; conserver le plus simple si LoRA n'apporte rien.

[INTERPRÉTATION] **Réserve 1.09** : audit de licence et d'inputs antérieurs au correctif sur l'oracle développeur. Le jeu de 129 issues échoue au seuil train. La réserve ne sera activée que si au moins 200 exemples train ont de vrais symptômes, des candidats non révélés par le correctif et des projets test indépendants ; sinon, **aucune réserve admissible n'est démontrée**.

## Ce qui manque pour démarrer

[FAIT] Les exécutables Git, Python, Docker, Java, Kaggle CLI et `nvidia-smi` sont trouvés dans le PATH, ainsi que `.venv/Scripts/python.exe`. Leur fonctionnement, les comptes, le daemon Docker, les quotas Kaggle et les bibliothèques de training n'ont pas été testés dans cette analyse. Rien n'a été installé.

[INCONNU] Points précis à résoudre, avant construction ou training :

- Validation du choix et du périmètre de 1.08 ; preuve de la nécessité du code pour 3.02.
- Licences des textes/patches/extraits et droits de redistribution, correspondances SHA, métadonnées de datasets épinglées et hashes.
- Comptages après filtres et partitions disjointes ; au moins 200 train **par profil**.
- Récupération des snapshots source BugHunter et qualification de la cible temporelle.
- Pour 1.09 : licence de l'oracle et entrées symptôme sans futur correctif.
- Accès réseau aux archives ; l'échec du navigateur Zenodo/Figshare n'établit pas une impossibilité générale d'accès.
- Token GitHub éventuellement nécessaire pour enrichissement par API et limites de débit ; pas nécessaire en principe pour lire les métadonnées publiques vérifiées ici. Aucun token existant n'a été lu.
- Identifiants Kaggle, quota GPU et internet du notebook : non vérifiés ; pas de besoin démontré de token HF pour le modèle public, sous réserve de débit/disponibilité.
- Pour les tests SWE-bench : Docker fonctionnel, images/revisions compatibles et espace disque mesuré avant téléchargement.
- Pour LoRA : versions compatibles Torch/Transformers/PEFT/TRL/bitsandbytes, JSON strict, test de chargement et mémoire sur le GPU réellement attribué.

[FAIT] Le modèle public Qwen2.5-1.5B-Instruct et sa licence Apache-2.0 sont documentés par Qwen. PEFT décrit le fine-tuning après quantification et préparation du modèle. [Fiche Qwen](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), [documentation PEFT](https://huggingface.co/docs/peft/developer_guides/quantization).

[INTERPRÉTATION] Un pilote LoRA 1.5B quantifié, petits batchs et contexte borné est une piste raisonnable sur T4/P100 ; ce n'est pas une compatibilité ni un pic mémoire mesurés. Le dtype doit être vérifié pour chaque GPU, sans supposer bf16 sur P100. Les heures indiquées sont des budgets estimatifs, pas des engagements ni des résultats.

[FAIT] Cette intervention a uniquement lu des fichiers et des sources publiques, puis écrit ce nouveau rapport. Aucun corpus construit, génération, entraînement, lancement Kaggle, installation, modification de route/garde-fou/consigne ou changement de sélection n'a été effectué.

[INTERPRÉTATION] Statut : **prototype**. Dataset public, licence déclarée et label d'outil ne prouvent ni absence de contamination du pré-entraînement, ni causalité, ni bénéfice du fine-tuning. Les deux profils prioritaires restent des propositions conditionnelles ; les dix autres idées restantes ne sont pas validées par cette analyse.
