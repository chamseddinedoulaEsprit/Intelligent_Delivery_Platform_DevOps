## Mise ? jour post-score ? 11 octobre 2026

[FAIT] Les r?f?rences ont ?t? r?cup?r?es ? la r?vision Defects4J fig?e et v?rifi?es. L?audit structurel pr?-score puis l?analyse selon la r?gle gel?e sont disponibles dans `LOCALIZATION_24_POSTSCORE_ANALYSIS_20261011.md`. Sur 24 cas, 17 sont ?valuables et 7 ont une cible absente du pool. D?cision : **? aucune valeur de classement d?montr?e ?**. Le JSON d?taill?, le gabarit de revue humaine vierge et le manifeste SHA256 sont dans `results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/`. Le rapport initial ci-dessous documente l??tat avant r?cup?ration des r?f?rences; il est conserv? comme historique.

# Rapport d'execution one-shot — localisation Defects4J

Date: 2026-10-11 (Africa/Tunis). Le rapport ne modifie ni le protocole gele, ni les entrees, ni la route, ni le profil 2.03.

## Execution et integrite

[FAIT] Le notebook Kaggle v2 a termine une seule execution d'inference sur GPU Tesla T4, en Hugging Face, avec la base `Qwen/Qwen3-4B-Instruct-2507`, revision `cdbee75f17c01a7cc42f958dc650907174af0554`, quantification NF4, consigne B, `temperature=0`, graine 42, `max_new_tokens=512`, et limite de prompt 4096. Aucun adaptateur n'a ete charge et aucune reference n'etait attachee.

[FAIT] Les 24 sorties sont presentes et uniques. Les 8 fichiers declares dans `output_hashes.json` ont ete verifies localement par SHA256 et taille, sans ecart. Les sorties brutes sont dans `results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/generations.jsonl` (SHA256 `cd32c96f9469388f8de2ea7a344bdbde17eb37490d1db1c1a45a239ca56462f1`). L'archive Kaggle est `localization-v2-one-shot-20261011T012904Z.zip` (SHA256 `9a6b5e3c288e4ca47405b10cdb4054f20962373bc9dbc69c7784e311943b2384`).

## Resultats avant references

| Mesure de sortie/contrat | Compress (8) | Jsoup (8) | Time (8) | Total (24) |
|---|---:|---:|---:|---:|
| JSON et schema valides | 8 | 8 | 8 | 24 |
| Acceptees par le garde-fou | 8 | 8 | 8 | 24 |
| Rejetees par le garde-fou | 0 | 0 | 0 | 0 |
| Abstentions du modele (`insufficient_evidence`) | 6 | 5 | 7 | 18 |
| Reponses `candidate` | 2 | 3 | 1 | 6 |
| `authorizes_execution=true` | 0 | 0 | 0 | 0 |
| Fin naturelle EOS | 8 | 8 | 8 | 24 |
| Limite de 512 tokens atteinte | 0 | 0 | 0 | 0 |
| Tokens generes | 1788 | 1820 | 1471 | 5079 |

[FAIT] Le garde-fou a accepte les 24 schemas, les citations structurelles references dans les six reponses candidates sont passees par les controles automatiques, et aucune sortie n'autorise une execution. Cela ne juge ni la pertinence semantique des citations, ni la verite causale, ni le classement par rapport aux cibles.

## Blocage avant audit cible et scoring

[FAIT] La reservation locale `defects4j-new-holdout-reservation-v1/reservation.json` concerne bien 24 identifiants, avec `labels_inspected=false`. La file d'execution conserve `training_approved=false` et les artefacts de reproduction indiquent seulement la version buggy, les traces et les fichiers candidats.

[FAIT] L'instantane local `datasets/public-sources-20261009/Defects4J/framework/projects/{Compress,Jsoup,Time}/patches/` ne contient que les patchs numerotes 1 a 8. Aucun des patchs correspondant aux 24 identifiants reserves n'est present dans cet instantane local. L'archive de reproduction ne contient pas de patchs. Les references exactes ne sont donc pas disponibles dans le depot local pour ces 24 cas.

[INCONNU] Faute de references locales exactes, le nombre de cibles faibles absentes du pool est inconnu. L'audit pre-score des signaux structurels reliant les cibles aux noms, chemins, positions et longueurs ne peut pas etre effectue. Les metriques de classement, les baselines, les intervalles bootstrap et la regle de decision gelee ne sont donc pas calcules. La conclusion de classement n'est pas determinee par cette execution.

[FAIT] Les fichiers de patch Defects4J sont une source de reference possible pour le chevauchement faible ; la documentation officielle de Defects4J decrit les patchs par bug et les classes modifiees comme des metadonnees. Ce chevauchement reste une cible faible, pas une preuve de causalite ([README officiel Defects4J](https://github.com/rjust/defects4j/blob/master/README.md), [guide de bug-mining](https://github.com/rjust/defects4j/blob/master/framework/bug-mining/README.md)).

## Revue humaine

[FAIT] Le fichier `LOCALIZATION_24_HUMAN_REVIEW_TEMPLATE_20261011.csv` contient 24 lignes issues uniquement des generations gelees. Les champs de jugement humain sont vierges. Les 18 abstentions restent incluses pour l'examen du caractere approprie de l'abstention; les six candidats incluent les IDs de preuves et explications proposees. Les colonnes pour les futurs distracteurs BM25 et leur revue humaine sont aussi vides, car cette baseline n'a pas ete calculee. Aucun reviewer n'est pre-rempli.

## Decision d'etat

[FAIT] L'inference one-shot a ete executee et ses sorties sont figees. La mesure du classement est bloquee faute de references exactes; aucune conclusion de gain ou de non-gain de classement n'est formulee.

[INTERPRETATION] En usage produit, ces sorties ne justifient pas encore l'activation de la route. Les 18 abstentions sur 24 reduisent la couverture, et la pertinence des six explications candidates doit etre revue. Maintenir le prototype, la route desactivee et la politique sans execution automatique.

[INCONNU] La performance sur incidents CI reels, la validite causale, l'effet sur le temps de diagnostic et la generalisation a d'autres projets restent inconnus.

## Etape concrete necessaire pour achever l'evaluation 2.03

Acquerir, depuis la revision Defects4J deja fixee, les references de patch pour les 24 bugs sans les ajouter aux entrees, consigner leurs empreintes dans un fichier de labels separe, puis executer l'audit des fuites structurelles avant tout score. Si cet audit et les references sont complets, calculer ensuite les metriques et baselines selon le protocole deja fige. Les sorties Qwen ne doivent pas etre regenerees.

## Limites a conserver

- Contamination possible de Defects4J dans le pre-entrainement de Qwen.
- Le patch represente un chevauchement faible, non une localisation causale.
- Le pool est majoritairement construit depuis le meme paquet et ne reproduit pas entierement un incident CI reel.
- Les extraits et traces sont tronques selon les plafonds pre-enregistres.
- Le bootstrap par cas ignore la correlation intra-projet; ses intervalles peuvent etre optimistes. Aucun resultat autonome n'est interprete pour Time (8 cas, insuffisant pour une conclusion de projet robuste).
- La campagne de 24 cas est une evaluation ponctuelle sur cette configuration. Toute modification de consigne ou parametre requerrait un nouveau jeu scelle.
