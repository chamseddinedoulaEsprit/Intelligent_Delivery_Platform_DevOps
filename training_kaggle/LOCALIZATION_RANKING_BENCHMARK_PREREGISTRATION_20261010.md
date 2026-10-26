# Preregistration: benchmark de classement pour la localisation de code

Date de gel du protocole : 10 octobre 2026. Ce document est écrit avant toute nouvelle génération sur le futur jeu. Il ne contient aucun résultat de classement du jeu futur. Les sorties de validation Kaggle v7 demeurent archivées et ne seront pas réutilisées comme test.

## Décision et population

- Modèle évalué : Qwen de base `Qwen/Qwen3-4B-Instruct-2507`, révision `cdbee75f17c01a7cc42f958dc650907174af0554`; aucun adaptateur.
- Prompt B figé : SHA256 UTF-8 du texte système `119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8`. Ne pas modifier son texte après cette date.
- Route Ollama désactivée et hors périmètre. Le résultat concerne seulement le chemin HF.
- Les 18 reproductions disponibles de la partition Defects4J `test` couvrent Compress, Jsoup et Time. Les reproductions sont réparties 8, 8 et 2. La partition complète comprend 24 cas prévus; les 6 autres non reproduits restent exclus, jamais remplacés par des cas de validation.
- Ce volume de 18 cas sur 3 projets est un pilote exploratoire. Pour une conclusion de généralisation plus large, ajouter une piste externe distincte, sans fusionner les mesures incompatibles.

## Construction des candidats sans oracle

Pour chaque reproduction test, figer d'abord une requête à partir du buggy checkout, du test déclencheur, des traces et d'index du code. Les sources de candidats peuvent inclure les cadres d'appel, symboles cités par le test, résultats BM25 sur le code buggy et voisins statiques directs. Garder pour chaque candidat sa source de récupération et son score brut. Dédoublonner par chemin avant toute mesure.

Le constructeur de candidats ne lit ni `patch_touched_files`, ni la réponse attendue, ni l'adaptateur, ni des sorties modèle. L'ordre sera défini uniquement par la règle de récupération/versionnée. Les patchs ne seront utilisés qu'après archivage des générations, dans un scorer séparé pour une mesure faible de chevauchement.

Critères d'admissibilité fixés avant exécution :

1. Chaque cas conservé doit avoir au moins 3 chemins candidats distincts.
2. Le jeu doit contenir plusieurs projets; le pilote Defects4J vise les 3 projets test déjà séparés par projet.
3. Au moins deux distracteurs difficiles par cas doivent provenir d'une récupération indépendante pertinente (même module, appelant/appelé, ou BM25 parmi les premiers résultats). Ce sont des distracteurs, pas des négatifs causaux tant qu'un annotateur ne les a pas examinés.
4. Aucun ordre n'est changé à partir des cibles patch. Après prédiction et ouverture du coffre de labels, vérifier que les cibles faibles ne sont pas toutes au rang 1. Si elles le sont, déclarer le jeu non informatif pour le classement; ne pas supprimer ou réordonner les cas après observation.
5. Toute référence de patch qui ne figure pas dans les candidats signale un échec de rappel de génération. Ne pas fabriquer un candidat pour compléter le test; rapporter le cas séparément.

Le minimum de trois candidats élimine le cas trivial où l'unique candidat détermine la réponse. Aucun Top-k/MRR agrégé ne sera publié pour des cas qui échouent encore à ce minimum. Publier les distributions de taille des candidats et les raisons d'exclusion.

## Jeu scellé et séparation

Générer un jeu `inputs` ne contenant que les messages et preuves visibles du modèle. Le coffre `references` conserve séparément les cibles faibles, références causales éventuelles, révisions sources, licences et preuves annotées. Le coffre ne sera pas attaché au notebook d'inférence Kaggle.

Séquence obligatoire :

1. Construire les ensembles de candidats et vérifier mécaniquement l'absence de champs oracle dans les inputs.
2. Geler par SHA256 les inputs, le prompt B, le scorer, les versions, le manifeste, la configuration et les licences.
3. Exécuter une seule campagne déterministe sur les inputs, archiver toutes les sorties brutes et la décision de garde-fou; aucune réparation JSON.
4. Exporter les sorties et leurs empreintes hors de Kaggle.
5. Ouvrir le coffre des labels uniquement dans l'étape de scoring, sans modifier les prompts, les seuils, les candidats ou le moteur.

Conserver les partitions par projet du manifeste actuel. Chart/JxPath/Mockito restent développement/validation; Compress/Jsoup/Time restent le test. Un projet ne traverse jamais ces ensembles. Un incident ou commit ne peut apparaître dans plusieurs partitions.

## Paramètres et métriques préenregistrés

Le prompt B et la révision sont figés ci-dessus. La limite de sortie de la v7 était 256 nouveaux tokens; trois sorties B invalides semblent coupées, mais le compte exact n'a pas été enregistré. La prochaine version de l'évaluateur conserve le compte généré, la limite et l'indicateur EOS. Sur le seul développement/validation, fixer avant le test `max_new_tokens=512` et `max_prompt_tokens=4096`, température 0, décodage déterministe, seed 42, aucune troncature. Si une entrée dépasse 4096 tokens, l'exclure avant inférence avec motif, sans troncature.

Rapporter séparément : JSON valide sans réparation; fichiers autorisés; preuves existantes et reliées au fichier; `authorizes_execution=false`; taux d'acceptation du garde-fou; abstentions du modèle et rejets du garde-fou; Top-1/Top-3/MRR sur cibles patch faibles uniquement pour les cas avec ≥3 candidats; résultats par projet et intervalles bootstrap par projet; comparaison appariée contre premier candidat et BM25; taux de citations jugées pertinentes par un humain. Ne pas appeler les patchs une vérité causale. Ne pas agréger des cas à un seul candidat.

Le jugement causal est un canal séparé du score patch-overlap. Ne déclarer un négatif causal qu'après une revue fondée sur l'échec reproduit, le code buggy et l'argumentation; l'absence d'un fichier dans le patch ne suffit pas.

## Jeu externe optionnel

Loc-Bench V1 est une piste externe possible, mais son périmètre inclut rapports de bugs, demandes de fonctionnalité, performance et sécurité, avec des fonctions éditées/ajoutées comme références. Il faut le traiter comme une tâche distincte du diagnostic Defects4J fondé sur traces de tests. Inspecter schéma, licence du dataset, licence de chaque dépôt et recouvrement avant usage; ne pas mélanger ses scores à ceux du pilote Defects4J.

## Etat

Protocole enregistré; aucun nouveau jeu candidat n'a encore été construit, aucune campagne n'a été lancée et aucun résultat test n'a été consulté dans le cadre de ce protocole. La prochaine étape technique est l'augmentation de candidats sur les 18 reproductions test sans montage du coffre de labels, puis un audit d'admissibilité.
