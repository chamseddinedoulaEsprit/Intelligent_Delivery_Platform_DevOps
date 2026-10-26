# Etat et resultats de l'evaluation Hugging Face - 10 octobre 2026

Le kernel prive `chamsdl/idp-qwen3-localization-hf-eval-v1` a termine avec succes (version 7). Les artefacts Kaggle ont ete recuperes et toutes les empreintes listees dans `output_hashes.json` ont ete revérifiees localement. Le dossier complet est `results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/`; le ZIP d'origine est conserve dans le dossier parent. Les tentatives anterieures restent archivees.

Cette experience mesure uniquement le modele Hugging Face sur les 8 exemples figes de validation (Chart, JxPath, Mockito), avec le chevauchement de fichiers du patch comme cible faible. Elle ne mesure ni la causalite ni la route Ollama. Aucun artefact historique n'a ete ecrase.

## Verifications d'execution

- Modele et tokenizer : `Qwen/Qwen3-4B-Instruct-2507`, revision resolue `cdbee75f17c01a7cc42f958dc650907174af0554`.
- GPU : Tesla T4. QLoRA NF4, double quantification, calcul et poids `float16`, attention eager.
- SHA256 attendus de l'adaptateur et de la validation : concordants avec `run_config.json` et `manifest.json`.
- `jsonschema` 4.26.0 est present dans Kaggle. Prompts mesures sans troncature : A 1011-1609 tokens, B 1297-1925 tokens, limite 2048.
- Decodage : seed 42, temperature 0, `do_sample=false`, un faisceau, maximum 256 nouveaux tokens.
- C non executee : `lm-format-enforcer` n'etait ni installe ni importable. La condition n'a pas ete simulee.

## Resultats observes

| Condition | Modele | JSON conforme | Accepte par garde-fou | Top-1 patch | Top-3 patch | MRR patch |
|---|---|---:|---:|---:|---:|---:|
| A consigne actuelle | Base | 8/8 | 4/8 | 4/8 | 4/8 | 4/8 |
| A consigne actuelle | Adaptateur | 8/8 | 3/8 | 3/8 | 3/8 | 3/8 |
| B consigne detaillee | Base | 7/8 | 7/8 | 6/8 | 7/8 | 6.5/8 |
| B consigne detaillee | Adaptateur | 6/8 | 6/8 | 6/8 | 6/8 | 6/8 |

Sur A, les huit sorties de base et d'adaptateur ont des fichiers autorises, des identifiants de preuve connus et `authorizes_execution=false`; toutefois, plusieurs sorties sont rejetees par le garde-fou pour d'autres exigences, notamment la relation fichier-preuve. Sur B, les controles fichier, preuve et autorisation passent respectivement 7/8 pour la base et 6/8 pour l'adaptateur. La conformite au schema est syntaxique et ne valide pas la pertinence semantique des citations.

Baselines sur les memes 8 cas : premier candidat 7/8 Top-1, 8/8 Top-3 ; BM25 7/8 Top-1, 8/8 Top-3 ; la permutation aleatoire a graine fixe egalement 7/8 et 8/8 dans cette realisation unique. Cette egalite est observee sur ce petit jeu ; le protocole n'a fait qu'un tirage aleatoire, donc ce resultat n'est pas une estimation stable de l'esperance aleatoire. La plupart des listes candidates sont courtes ou contiennent des doublons.

Diagnostic supplementaire, sans nouvelle generation de modele : `diagnose_localization_random_baseline.py` a evalue 10 000 permutations aleatoires sur les memes dossiers, en dedupliquant les chemins candidats et sans modifier les resultats originaux. Top-1 moyen = 87,62 %; percentiles de simulation 2,5-97,5 = 75-100 %; Top-3 = 100 % dans chaque tirage. Six des huit cas n'ont qu'un seul chemin candidat unique, et ce chemin chevauche le patch. Pour les deux autres cas, la probabilite aleatoire Top-1 est 50 %. Cela explique pourquoi le classement aleatoire atteint presque toujours 7/8 : cette validation mesure peu la capacite de classer. Ces percentiles caracterisent uniquement le hasard sur ces huit listes candidates, pas l'incertitude statistique sur une population de bugs.

Comparaison appariee Top-1 au premier candidat : A-base 0 gain, 3 pertes, 5 egalites ; A-adaptateur 0 gain, 4 pertes, 4 egalites ; B-base 0 gain, 1 perte, 7 egalites ; B-adaptateur 0 gain, 1 perte, 7 egalites. Les cibles restent les chevauchements avec le patch, pas une verite causale.

Jeu synthetique d'abstention : base 8/24 abstentions correctes (33,3 %) ; adaptateur 1/24 (4,2 %). Les 24 prompts derivent de seulement 8 dossiers parents et ne sont donc pas 24 observations independantes. La revue humaine des citations reste en attente : 20 lignes sont fournies dans `human_review_template.jsonl`.

Les intervalles bootstrap par projet figurent dans `metrics.json`. Ils ne sont pas tres informatifs avec seulement trois projets; les valeurs rapportees sont descriptives et instables.

## Decision et limites

Le seuil d'acceptation de 90 % n'est atteint par aucune condition : le meilleur est B-base a 7/8 (87,5 %). Le garde-fou doit rester ferme, l'adaptateur ne doit pas etre branche, et le resultat ne justifie pas une activation en assistance encadree. La base Qwen reste la reference de ce chemin HF. L'adaptateur n'ameliore pas les mesures sur ce jeu reduit. Garder le profil au statut prototype, sans affirmation d'expertise.

La condition B-base a une conformite et une acceptation elevees mais demeure sous le seuil; les baselines triviales egalent ou depassent la localisation patch sur ce jeu. La priorite est une validation plus large, des cas d'abstention independants et la revue humaine des citations. Ne pas reentrainer sur la base de ces seuls resultats. N'appliquer aucune conclusion a Ollama.

## Tentatives precedentes conservees

- Versions 1 et 2 : echecs avant generation, respectivement verification de revision tokenizer et source de donnees Kaggle absente.
- Version 5 : `/kaggle/input` vide car le constructeur avait omis `dataset_sources`; le constructeur est corrige.
- Version 6 : pre-controles reussis, puis erreur de peripherique entre masque CPU et tokens GPU; le placement a ete corrige.
- Version 7 : execution achevee, sorties ci-dessus.

Les journaux des versions 5 et 6 sont dans `results/localization-hf-eval-kaggle-v1-attempt5/` et `attempt6/`. Les details de l'execution achevee sont dans `hf-evaluation-run.log`, `run_config.json`, `manifest.json` et `output_hashes.json` du dossier de resultats.

## Audit des sorties B, cas par cas

Audit derive des sorties archivees, sans generation supplementaire : `diagnostic/condition-b-case-audit.json`. Un candidat unique signifie un seul chemin distinct apres deduplication, meme si plusieurs lignes candidates repetaient ce chemin. Les comparaisons Top-1 ci-dessous sont uniquement des chevauchements avec la cible faible du patch.

### Un seul chemin candidat distinct

- Chart-3 : base = candidat accepte, chevauche la cible faible; adaptateur = rejet du garde-fou (`invalid_json`).
- Chart-5 : base et adaptateur = candidat accepte, chevauche la cible faible.
- Chart-6 : base et adaptateur = candidat accepte, chevauche la cible faible.
- Chart-8 : base et adaptateur = candidat accepte, chevauche la cible faible.
- JxPath-5 : base et adaptateur = candidat accepte, chevauche la cible faible.
- Mockito-7 : base et adaptateur = candidat accepte, chevauche la cible faible.

Aucun score de classement agrege n'est rapporte pour ces six cas a candidat unique, car le choix est impose par l'ensemble de candidats.

### Plusieurs chemins candidats distincts

- Chart-1 : base = mauvais premier fichier choisi (`LegendItemCollection.java`); il est dans la liste, mais la cible faible `AbstractCategoryItemRenderer.java` est seconde. Le garde-fou accepte la sortie. Adaptateur = rejet du garde-fou (`invalid_json`).
- Chart-4 : base = rejet du garde-fou (`invalid_json`). Adaptateur = candidat accepte; son premier fichier `XYPlot.java` chevauche la cible faible.

Parmi les sorties non Top-1 des deux modeles : trois sont rejetees par le garde-fou pour JSON invalide (base Chart-4; adaptateur Chart-1 et Chart-3), une est un mauvais premier fichier autorise (base Chart-1), aucune n'est une abstention explicite du modele, et aucune ne propose de fichier hors liste. Un rejet `invalid_json` n'est pas une abstention du modele : la reponse brute n'a pas pu etre interpretee selon le contrat.
