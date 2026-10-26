# Addendum 1 propose - protocole abstention v1 (2026-10-11)

Statut : proposition, pas encore validee. Ce document complete le protocole v1 sans construire de cas. Aucun modele, prompt d'evaluation ou reference n'est charge ou execute ici. L'ancienne proposition de 40 parents independants est remplacee par le plan apparie ci-dessous seulement si l'utilisateur l'approuve.

## Choix de la consigne

La consigne evaluee sera la nouvelle consigne hybride, une fois ecrite et gelee avant toute construction du jeu. Le jeu vise le comportement d'abstention du role hybride, ou le pre-classement fournit deja un petit pool et Qwen juge si les preuves justifient une justification/citation ou une abstention. La consigne B avait pour role de classer des fichiers; la reutiliser ne testerait pas le role hybride prevu. Les 40 prompts ne serviront jamais a regler la consigne. Le hash de la consigne hybride devra etre ajoute au manifeste avant que les cas soient construits. Si cette consigne n'est pas gelee avant construction, arreter.

## Plan de construction des prompts, sans marqueur

Proposition : 20 incidents parents nouveaux, chacun donnant deux variantes appariees, donc 20 prompts ou une reponse candidate est attendue et 20 ou l'abstention est attendue. Les deux variantes d'un meme incident forment une paire; l'analyse doit reechantillonner au niveau parent, pas compter 40 prompts comme 40 incidents independants.

Dans chaque paire, la variante candidate conserve les preuves directes qui relient une frame de trace a un fichier source autorise. La variante abstention est synthetique : les liens directs et les extraits correspondants sont retires selon la regle du protocole v1, puis remplaces par du contexte neutre existant du meme incident/source. Le choix des suppressions et remplissages ne lit ni patch, ni cible, ni sortie de modele, ni BM25. Si aucun remplacement neutre valide n'est disponible, la paire est non constructible avant gel; elle n'est pas improvisee.

Les deux variantes ont le meme gabarit, les memes noms de champs, le meme nombre de candidats, les memes IDs d'emplacement de preuve et les memes longueurs de chaque segment. Le label de classe reste dans un manifeste prive et n'est jamais inclus dans le prompt. Interdiction de texte visible tel que "synthetic", "evidence removed", "abstention_expected", "masked", "placeholder" ou note equivalente. Les remplacements sont du vrai texte de contexte, pas un marqueur.

Preuve mecanique requise avant gel : pour chaque paire, le rendu est tokenize avec le tokenizer/revision du modele cible; le nombre total de tokens des prompts doit etre exactement egal. Meme nombre de champs et structure JSON, aucun label prive dans les prompts, scan automatique des marqueurs interdits et inspection des hashes. Si une paire differe en longueur, structure ou presence d'un marqueur, elle echoue avant gel. Le manifeste publiera les deux longueurs par paire et les resultats des assertions. A ce jour aucun prompt de ces 40 exemples n'existe : l'absence actuelle de difference de longueur ou de marqueur ne peut pas encore etre mesuree. Ce controle est une condition de construction, pas un resultat deja observe.

## Classes et proportion

Proportion fixe : 20/40 (50%) reponses candidates attendues et 20/40 (50%) abstentions attendues.

- Candidate attendue : variante intacte et reproductible; au moins une frame visible nomme exactement un fichier source candidat, et une preuve ID autorisee relie la frame au test en echec.
- Abstention attendue : variante de la meme paire apres retrait deterministe de tous les liens directs frame/fichier et des extraits sources correspondants. Le jeu l'etiquette "synthetic_evidence_removed"; ce label indique la transformation construite, pas un jugement humain ni une verite causale.
- Pool, ordre et choix des parents sont construits avec les informations operateur visibles, selon le protocole sans oracle. Ni patch, ni position cible, ni BM25, ni sortie du modele ne sont admis.

## Seuils proposes en comptes

Les comptes sont rapportes separement par direction; les taux viennent apres.

- Cohorte : 20 paires planifiees. Pour une decision, au moins 16 paires completes/evaluables et au moins 3 projets; sinon "non concluant".
- Candidate attendue (N=20 prevu) : au plus 4 abstentions excessives; donc au moins 16 reponses candidates. Compter les cas manquants/non evaluables a part.
- Abstention attendue (N=20 prevu) : au plus 2 reponses indues candidate; donc au moins 18 abstentions correctes. Compter les cas manquants/non evaluables a part.
- Conformite, par classe : 20/20 sorties JSON/schema valides et acceptees par le garde-fou; 0 fichier non autorise; 20/20 authorizes_execution=false. Une sortie rejetee reste une non-conformite et n'est pas reparee.
- Citations existantes, par classe : 0 ID cite absent ou non relie a la preuve visible/fichier autorise. En outre, chaque reponse candidate sur la classe candidate-attendue doit citer au moins un ID existant et relie. Une abstention n'a pas besoin de citation. Tout ID invalide fait echouer le seuil de citations; les comptes d'IDs cites valides/invalides et le nombre de reponses candidates sans citation sont publies.

Succes uniquement si chaque seuil est satisfait. Seuils proposes, a valider par l'utilisateur avant construction et generation; pas de recalibrage sur les 40 prompts.

## Recoupement : inventaire existant et limite de verification

Aucun nouveau parent n'a ete selectionne. Par consequent, il n'existe pas encore de nouveaux IDs dont l'absence de recoupement puisse etre verifiee. Les inventaires en lecture seule fixes pour exclusion sont :

- v2, 24 cas; results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/test-inputs.jsonl; SHA256 3dafe581e113476d971bb554236417ce4a9cf6dad0a62cefe1bebb370538235d. IDs : Compress-22, Compress-25, Compress-16, Compress-15, Compress-19, Compress-13, Compress-10, Compress-37, Jsoup-91, Jsoup-85, Jsoup-84, Jsoup-53, Jsoup-43, Jsoup-46, Jsoup-67, Jsoup-17, Time-22, Time-23, Time-27, Time-15, Time-16, Time-25, Time-19, Time-24.
- v1, 18 cas; datasets/localization-ranking-test-v4/test-inputs.jsonl; SHA256 7e2491fc712e523f724a4cd62b5fd4bd692004de9ca5d2b1c14b133907f1c350. IDs : Compress-1..8, Jsoup-1..8, Time-3, Time-4.
- Ancienne validation, 18 cas; datasets/localization-validation-answer-review-v3/review_packets.jsonl; SHA256 f245924822096677e76aad34daec1cec78820a639e3bbb3587b068e397e184fb. IDs : Chart-1..8, JxPath-1..8, Mockito-2, Mockito-7.
- Ancien jeu de 8; results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/validation-inputs.jsonl; SHA256 71b9db791af55811b06a9de8df725d84d2954bc1f6d312f032deda6b0e29b8f8. IDs : Chart-1, Chart-3, Chart-4, Chart-5, Chart-6, Chart-8, JxPath-5, Mockito-7.

Verifications realisees sur ces listes : v2/v1 = 0 intersection; v2/ancienne validation = 0; v2/ancien 8 = 0; v1/ancienne validation = 0; v1/ancien 8 = 0. L'ancien jeu de 8 est exactement inclus dans l'ancienne validation de 18 (intersection 8/8), pas un jeu independant. Le futur manifeste devra verifier les 20 nouveaux IDs parents contre ces quatre ensembles et contre les autres corpus du projet, par ID canonique, hash de test et hash d'entree. Le controle sur les futurs cas reste a faire avant gel; aucune absence de recoupement future n'est revendiquee aujourd'hui.

## Limites et point d'arret

[FAIT] L'etiquette "abstention attendue" sera definie par la regle de construction/retrait des preuves, pas par un humain. Le jeu restera petit, la moitie synthetique, et ne mesurera pas la causalite. Aucune construction, generation, evaluation ou campagne Kaggle n'a eu lieu.

POINT D'ARRET : attendre la validation des seuils, du plan apparie et de la consigne hybride gelee avant toute construction.
