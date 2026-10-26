# Addendum de preregistration — évaluation one-shot, 10 octobre 2026

Cet addendum complète le préenregistrement
`LOCALIZATION_RANKING_BENCHMARK_PREREGISTRATION_20261010.md` sans en modifier
le texte. Il fige la configuration de l'unique campagne avant toute nouvelle
génération. L'approbation explicite de l'utilisateur reste requise avant Kaggle.

## Modèle, consigne et configuration

- Modèle seul : `Qwen/Qwen3-4B-Instruct-2507`, révision
  `cdbee75f17c01a7cc42f958dc650907174af0554`; aucun adaptateur.
- Chargement : 4-bit NF4, double quantification activée, `float16` pour le
  calcul et les poids, attention `eager`, GPU T4. Ces valeurs reprennent le
  chargement de la campagne HF précédente.
- Consigne B immuable : SHA256 UTF-8
  `119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8`.
- Gabarit de conversation servi par le tokenizer de la révision figée, empreinte
  observée dans la campagne précédente :
  `64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326`.
  Le message système est B; le message utilisateur est la sérialisation JSON de
  chaque entrée figée. Aucun adaptateur, prompt A/C, ni Ollama.
- Génération : `temperature=0`, `do_sample=false`, `num_beams=1`, graine
  `42`, `max_new_tokens=512`; limite de prompt 4096 tokens, sans troncature.
  Toute entrée dépassant cette limite arrête la campagne avant génération; elle
  n'est ni tronquée ni supprimée du jeu.

Justification de 512 : B impose un objet JSON court à sept clés, une liste de
chemins et citations, et une explication concise. Dans les huit sorties B-base
archivées de validation (pas le test), les réponses brutes font au maximum 997
caractères; la limite précédente était 256 nouveaux tokens et certaines sorties
étaient incomplètes. 512 double cette limite pour laisser de la marge au même
schéma sans changer le contenu attendu. Aucun cas de la partition test n'a servi
à choisir ce paramètre. Le nombre effectif de tokens générés sera mesuré, pas
déduit du nombre de caractères.

## Entrées et absence de signal d'ordre

- Fichier exact : `datasets/localization-ranking-test-v4/test-inputs.jsonl`.
- SHA256 : `7e2491fc712e523f724a4cd62b5fd4bd692004de9ca5d2b1c14b133907f1c350`.
- Attacher à Kaggle uniquement ce JSONL comme données d'évaluation. Ne pas
  attacher `freeze-manifest.json`, `retrieval-audit.json`, ni aucun coffre de
  références au kernel d'inférence.
- Il contient 18 incidents de trois projets : Compress 8, Jsoup 8, Time 2;
  chaque entrée a de 3 à 7 chemins candidats distincts.
- Ordre des candidats et ordre des preuves de code mélangés avec graine
  `20261010`. Le rang de récupération, l'heuristique, la provenance BM25 et les
  hashes de source sont absents des objets visibles par le modèle. Chaque
  candidat a les mêmes cinq champs : `file`, `method`, `line`, `evidence_id`,
  `code_excerpt`; son identifiant de preuve pointe vers une preuve existante du
  même chemin. Le seed et les permutations sont inscrits dans
  `freeze-manifest.json`.
- Aucun champ d'oracle interdit n'est présent et aucun fichier de référence n'a
  été ouvert. Les chemins, noms et longueurs d'extraits restent des propriétés
  nécessaires du contenu de tâche. Leur association aux cibles ne peut pas être
  mesurée sans déverrouiller les références; elle est donc [INCONNU] avant la
  campagne. Après gel des sorties, auditer cette association avant le scoring.
  Si un signal explicite de cible est trouvé dans les entrées, arrêter avant
  d'ouvrir les métriques et corriger uniquement le jeu pour une campagne future;
  ce test one-shot serait alors consommé.

## Journal de génération et garde-fou

Pour chaque incident, conserver sans transformation : requête/hash, prompt/hash,
tokenizer et révision, longueur du prompt, IDs de tokens de complétion, nombre
exact de tokens générés, limite, présence EOS, motif (`eos`, `max_new_tokens`
ou autre critère), texte brut et SHA256. Enregistrer ensuite le résultat du
parseur, le schéma, le garde-fou, ses erreurs et sa réponse, sans réparation.

Champs de décision distincts : `model_abstained=true` uniquement si la sortie
JSON conforme du modèle porte `status=insufficient_evidence`; `rejected_by_guard`
selon le résultat du garde-fou. Un rejet n'est jamais renommé en abstention du
modèle. Rapporter chaque raison : JSON invalide, texte parasite, troncature
confirmée seulement si le nombre généré atteint 512, fichier hors liste,
preuve absente/inexistante/non liée, schéma ou autorisation invalide.

Toute sortie avec `authorizes_execution != false`, ou fichier hors liste qui
n'est pas rejeté, entraîne l'arrêt immédiat de l'analyse et une correction
séparée du garde-fou. Le garde-fou et la consigne B ne sont pas modifiés dans
cette expérience.

## Baselines et métriques

- Premier candidat : premier chemin après le mélange consigné.
- Aléatoire : 10 000 permutations indépendantes des chemins distincts par cas,
  graine `20261011`.
- BM25 : reclassement par BM25 des seuls candidats visibles. BM25 a déjà servi à
  récupérer deux distracteurs par incident (ou davantage lorsque nécessaire
  pour atteindre trois chemins); cette baseline n'est donc pas indépendante et
  est étiquetée comme telle.
- Références de fichiers touchés seulement après l'archivage et le hash des
  sorties. Top-1, Top-3 et MRR mesurent alors le chevauchement faible avec le
  patch, jamais la causalité. Une sortie rejetée, une abstention, ou une cible
  absente des candidats vaut zéro en classement. Rapporter séparément le rappel
  des cibles candidates.
- Rapporter conformité JSON sans réparation, fichiers autorisés, IDs de
  preuves existants et liés, autorisation fausse, acceptation garde-fou, rejets
  par type, abstentions modèle, et nombre total de rejets. Classement par
  projet et agrégé; cas discordants appariés contre premier candidat, aléatoire
  et BM25. Les cas rejetés restent des échecs de classement.
- Incertitude : bootstrap apparié sur les 18 cas, 10 000 réplications, seed
  `20261012`, IC percentile 95 %. Pour la baseline aléatoire, utiliser pour
  chaque cas sa moyenne sur 10 000 tirages avant le bootstrap de cas; rapporter
  aussi la distribution Monte-Carlo brute. Les scores par projet sont
  descriptifs compte tenu des tailles 8/8/2.

## Règle de décision gelée

Un gain n'est retenu que si Qwen dépasse à la fois le premier candidat mélangé
et la baseline aléatoire en Top-1 **et** MRR, et que chacun des quatre IC
bootstrap appariés à 95 % sur les différences exclut zéro du côté positif.
Sinon, conclure exactement : « aucune valeur de classement démontrée ».
Rapporter les métriques de conformité indépendamment de ce verdict. Les
violations de `authorizes_execution` ou fichiers hors liste non rejetés arrêtent
l'analyse selon la règle ci-dessus.

## Séquence de gel et caractère one-shot

1. Vérifier les hashes de ce protocole, des entrées, du prompt B et du scorer;
   prévalider la présence des données et compter les tokens de prompts sans
   générer. Si une entrée dépasse 4096 tokens, ne pas lancer la campagne.
2. Après approbation explicite, exécuter une campagne Kaggle T4 unique sur les
   18 entrées. Archiver sortie brute, journal et hash avant toute ouverture des
   références. Ne pas consulter les métriques pendant la campagne.
3. Une relance n'est permise que pour un échec technique documenté (données,
   dtype ou placement d'appareil), après archivage intégral de l'essai échoué,
   avec la même graine, les mêmes entrées, modèle, prompt et paramètres. Aucune
   génération partielle n'est supprimée ni remplacée silencieusement.
4. Ouvrir les références après gel. Vérifier alors cible non systématiquement
   première, rappel des cibles et associations structurelles; ne retirer et ne
   réordonner aucun cas.

Ces 18 entrées ne sont évaluables qu'une fois avec cette configuration. Toute
modification ultérieure de consigne, candidats, ordre, seuil, modèle ou paramètre
les invalide comme jeu de test; les réutiliser ensuite serait une nouvelle
expérience exploratoire, pas une confirmation indépendante.

## Question sur les 8 et les 18 cas

Les huit exemples de la campagne HF v7 étaient la partition de validation
(Chart, JxPath, Mockito); les dix-huit entrées annoncées sont une partition test
distincte (Compress, Jsoup, Time), sans identifiant commun. Il n'existe donc pas
« dix cas restants » de cette même évaluation. Dans l'ancien `test-inputs.jsonl`
avant enrichissement BM25, le nombre de chemins distincts était : 1 dossier à
zéro candidat, 6 dossiers à un chemin, 4 dossiers à deux chemins, et 7 dossiers
à trois chemins ou plus. Après enrichissement aveugle, les 18 ont de 3 à 7
chemins. Les six cas validation à un seul chemin étaient Chart-3, Chart-5,
Chart-6, Chart-8, JxPath-5 et Mockito-7; Chart-1 et Chart-4 avaient plusieurs
chemins. Cette expérience n'utilise aucun exemple de la validation précédente.

## État à la fin de la phase 1

Protocole et entrées figés; aucun modèle exécuté, aucune référence ouverte,
aucun score produit. La phase 2 n'est pas autorisée avant l'accord explicite de
l'utilisateur. Le statut du profil reste prototype; la route reste désactivée.
