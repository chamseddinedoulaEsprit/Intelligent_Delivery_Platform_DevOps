# Etat et plan d execution des 16 idees selectionnees

Date: 2026-10-11. Ce document distingue profils logiciels, composants, entrainement et validation metier. Il ne declare aucun modele expert.

[FAIT] Le catalogue `docs/ideas31/MATRICE.csv` marque 16 idees selectionnees. Chaque idee a un JSON de configuration dans `model_workflow/profiles-v21/`, mais une configuration de profil ne prouve ni un modele entraine, ni une validation sur donnees reelles.

[FAIT] La matrice de tests durcis rapporte des tests de contrat sur fixtures. Ces tests prouvent le comportement logiciel delimite, pas la precision metier, la generalisation, ni l amelioration d une equipe CI/CD.

[INTERPRETATION] Pour terminer le projet de facon realiste, garder un profil produit par idee mais assembler les decideurs selon le type de probleme: LLM/RAG pour l explication et le langage, ML supervise pour les predictions numeriques, regles/scanners pour les controles deterministes, graphes pour les dependances, et un moteur de politique pour autoriser ou refuser les actions.

## Etat des idees selectionnees

| ID | Idee | Etat dans la matrice | Approche principale pour completer | Porte de validation avant usage |
|---|---|---|---|---|
| 1.01 | Le developpeur et le support CI doivent orienter un echec vers le bon diagnostic sans lire tous les logs. | `supervised_trainer_contract`; profile JSON present | Oui, modele independant possible derriere un contrat commun ; demarrer avec regles et abstention, LLM comme composant optionnel. Taxonomie a approuver avant entrainement. | Sur ce lot independant : amelioration du diagnostic utile a charge humaine constante, erreurs critiques et abstentions documentees, puis gain de temps mesure lors dun pilote. Un JS |
| 1.02 | Prevenir lauteur du commit ou loperateur CI dun risque dechec assez tot pour agir. | `supervised_trainer_contract`; profile JSON present | Oui, baseline independante en shadow si evenements historiques exploitables ; lalerte fiable reste conditionnee aux donnees. | Le signal depasse la frequence de base sur un test ulterieur, reste calibre dans les groupes utilises et arrive avant une action possible ; le pilote mesure son utilite reelle. |
| 1.03 | Aider le responsable dincident a communiquer une duree probable de restauration et a organiser lescalade. | `specialized_not_implemented`; profile JSON present | MVP descriptif possible apres collecte ; prevision ML a reporter. Modele de survie independant, avec service temporel reutilisable. | Intervalles correctement calibres par gravite/service, meilleure utilite que medianes historiques, et absence de degradation sur incidents longs. Aucun resultat de ce type nest acq |
| 1.04 | Eviter que le developpeur interprete chaque echec intermittent comme une regression ou neutralise un vrai | `partial_source_prototype`; profile JSON present | Oui, composant a regles independant ; aucun entrainement necessaire au premier palier. | Les cas stables ne sont pas signales, les melanges comparables le sont, et la revue reelle confirme une proportion utile des suspicions avec cout de relance acceptable. |
| 2.01 | Le SRE doit savoir si une action candidate est acceptable et quelles incertitudes subsistent. | `specialized_not_implemented`; profile JSON present | Oui en regles et inconnues explicites ; modeles de risque distincts a reporter. Ne pas condenser les sorties en score opaque. | Aucune inconnue critique ne devient une autorisation ; les futures probabilites sont calibrees sur cas ulterieurs comparables et les dommages sont effectivement suivis. |
| 2.02 | Lingenieur a besoin dune explication courte, verifiable et utile a linvestigation. | `partial_source_prototype`; profile JSON present | Oui comme dossier et explication consultative ; composant LLM/RAG optionnel. Aucun modele separe necessaire pour ordonner les faits. | Revue aveugle montrant des assertions fondees, limites reconnues et diagnostic plus rapide ; validite JSON et validite des IDs restent des controles intermediaires. |
| 2.03 | Reduire lespace dinvestigation du developpeur/SRE en identifiant les objets suspects. | `specialized_not_implemented`; profile JSON present | Oui pour quelques signatures et objets precis ; composant de ranking, modele independant facultatif. | Lobjet controle apparait dans le top-k, les avals ne sont pas systematiquement attribues comme causes, et la recherche humaine devient plus courte sur incidents reserves. |
| 2.08 | Choisir entre plusieurs actions plausibles sans confondre pertinence, succes et danger. | `absent_from_catalog`; profile JSON present | Oui, composant a regles partage avec le moteur de decision ; modele de ranking separe seulement si donnees. | Aucun candidat interdit propose a lexecution, ordre utile confirme sur cas reserves, puis amelioration mesuree de la resolution sans hausse des dommages. |
| 3.01 | Le release manager doit reperer un deploiement risque avant son execution et savoir quelles verifications | `supervised_trainer_contract`; profile JSON present | Oui pour checklist et collecte shadow ; modele independant si donnees mures. Ne pas annoncer la prediction validee aujourdhui. | Signal anticipatif utile au-dela des gates existants sur releases ulterieures, calibration et cout de blocage documentes, puis reduction dincidents dans un pilote adapte. |
| 3.02 | Orienter revue de code et tests vers les modules modifies les plus susceptibles de comporter un defaut. | `supervised_trainer_contract`; profile JSON present | Oui en ranking descriptif de revue ; modele independant a tester si attribution des labels est credible. | Plus de defauts confirmes trouves au meme budget dinspection sur periode reservee, sans fuite depuis les corrections futures. |
| 3.03 | Le responsable securite/release doit connaitre les vulnerabilites applicables a lartefact et appliquer un | `partial_source_prototype`; profile JSON present | Oui, scanner + regles ; composant de plateforme, aucun modele independant necessaire. | Artefact et base tracables, resultats attendus sur fixtures dintegration connues, decisions conformes a la politique et absence de  succes  silencieux pour scan incomplet. |
| 3.04 | Le SRE doit identifier les ecarts entre configuration attendue et observee avant quils ne provoquent une  | `partial_source_prototype`; profile JSON present | Oui, composant a regles prioritaire, aucun ML requis. | Tous les ecarts du perimetre convenu sont correctement expliques et les ecarts attendus filtres sans masquer les erreurs de configuration critiques. |
| 4.01 | Donner au release manager une estimation exploitable de la date de fin et des facteurs de retard. | `specialized_not_implemented`; profile JSON present | Oui en estimation descriptive bornee dune pipeline ; modele temporel independant plus tard, partage avec 4.05. | Intervalles calibres a plusieurs checkpoints, amelioration contre baseline et utilite pour les engagements ; un plus long chemin exact avec durees connues nest pas une prevision va |
| 4.02 | Informer le coordinateur de livraison des dependances susceptibles de bloquer ou retarder ses pipelines. | `partial_source_prototype`; profile JSON present | Oui pour portee expliquee et etat deterministe si liens types ; composant graphes. Probabilites a reporter. | Chemins et regles de blocage correctement appliques, impacts reels confirmes dans une integration controlee ; retards evalues separement lorsque la simulation existe. |
| 4.03 | Detecter une degradation assez tot pour que loperateur CI puisse intervenir. | `partial_source_prototype`; profile JSON present | Oui, detecteur statistique a regles ; modele multivarie independant optionnel. | Alertes utiles avec avance mesuree et budget de bruit accepte par loperateur sur une periode ulterieure ; le signal MAD seul ne prouve pas lanticipation. |
| 4.04 | Permettre a lequipe plateforme de comprendre les tendances, populations lentes et changements de fiabilit | `partial_source_prototype`; profile JSON present | Oui, fonctionnalite de plateforme analytique. Le nom historique du catalogue  clustering  est plus etroit que lobjectif demande et ne decrit pas le prototype actuel. | Chiffres reconcilies, populations explicites et consultation utile ; un test de charge avec objectifs definis est necessaire avant de revendiquer la grande echelle. |

## Regles communes de completion

[FAIT] Chaque idee conserve son propre identifiant, contrat entree/sortie, version de prompt si LLM, configuration d algorithme si ML, metriques, provenance et statut de validation. Les profils peuvent partager une base LLM ou une infrastructure, mais ne fusionnent pas les taches ni leurs preuves.

[FAIT] Une sortie de prototype ou de fixture n est pas un score de precision. Pour chaque prediction supervisee, il faut un jeu d evaluation temporel ou par depot/projet, sans fuite, une baseline specialisee et des intervalles d incertitude. Pour les taches sans labels, commencer par regles/RAG/graphes et collecte shadow.

[FAIT] Actions et remediations restent consultatives: aucun modele ne recoit un shell ou un actuateur; les regles deterministes controlent les permissions, le rayon d impact, les preconditions et l approbation humaine.

## Ordre de livraison conseille

1. **Socle commun**: formaliser les contrats par idee, provenance des donnees, masquage des secrets, stockage d evenements, feature flags, journalisation et evals reproductibles.
2. **Pipelines et qualite des donnees**: enregistrer disponibilite temporelle, groupes depot/projet, licences, classes et exclusions; constituer train/validation/test adaptes a chaque idee.
3. **Baselines specialisees**: entrainer ou calibrer uniquement les idees avec labels suffisants; utiliser regles/scanners/graphes pour les autres. Ne pas lancer d entrainement pour combler une absence de donnees.
4. **Evaluation hors ligne**: comparer baseline a la reference, analyser erreurs et calibrer les seuils sur validation uniquement; garder le test scelle.
5. **Integration shadow**: chaque profil lit les evenements et produit des sorties journalisees sans influencer decisions; revue des preuves et alertes.
6. **Promotion selective**: activer une idee seulement apres seuils propres a la tache, test de securite, revue humaine et feature flag. Les autres restent en prototype ou collecte de donnees.

## Statut actuel

[FAIT] Les idees ne sont pas toutes ? completes ? au sens de modeles entraines et valides. Les etats courants indiquent des contrats trainer, prototypes partiels, composants specialises a implementer ou une idee encore absente du catalogue. La suite doit terminer une idee a la fois selon sa porte de validation; certains profils se termineront par des regles ou un modele classique, sans fine-tuning LLM.

[FAIT] Le premier lot a finir est la campagne one-shot v2 de localisation de code 2.03. Son resultat ne validera que ce profil et cette configuration; il ne validera pas les 15 autres idees. La route produit reste desactivee tant que son propre critere n est pas satisfait.

[INCONNU] Les effectifs labellises utilisables, la precision hors echantillon et les seuils de promotion de plusieurs idees ne sont pas etablis ici; ils doivent etre verifies par source et par tache.

## Mise a jour du 11 octobre 2026 — execution 2.03 et statut de livraison

[FAIT] Le one-shot Hugging Face de la base Qwen sur les 24 entrees Compress/Jsoup/Time a termine sur T4. Les empreintes des sorties ont ete verifiees; 24/24 schemas ont ete acceptes, dont 18 abstentions et 6 propositions `candidate`. Aucun adaptateur n'a ete charge et aucun `authorizes_execution=true` n'a ete produit.

[FAIT] Le classement n'a pas ete calcule. Les references exactes des 24 bugs ne sont pas dans les artefacts locaux: l'instantane public Defects4J local ne contient, pour ces projets, que les patchs 1–8; la reservation des 24 reste `labels_inspected=false`. Sans references, ni audit pre-score des signaux structurels lies aux cibles ni score de chevauchement patch ne sont possibles. Voir `training_kaggle/LOCALIZATION_24_ONE_SHOT_REPORT_20261011.md`.

[FAIT] Le CSV `training_kaggle/LOCALIZATION_24_HUMAN_REVIEW_TEMPLATE_20261011.csv` prepare 24 lignes pour examiner la validite des preuves, leur pertinence, les explications candidates et les abstentions. Les champs de revue humaine restent vides.

[FAIT] L'etat de l'idee 2.03 reste **prototype**: un run d'inference a ete execute, mais l'evaluation de classement est incomplete et la route de production reste desactivee. Ce resultat n'evalue ni les 15 autres idees, ni la route Ollama.

## Definition operationnelle de « complet »

[FAIT] Dans ce projet, une idee ne sera declaree livree que lorsque ses cinq pieces seront presentes: (1) profil et contrat versionnes; (2) donnees ou regles/scanner/graphe adaptes avec provenance et licence; (3) baseline specialisee et jeu reserve sans fuite; (4) evaluation de ses propres criteres metier avec erreurs et incertitude; (5) integration shadow avec controles, puis promotion derriere feature flag. Un profil JSON, un notebook fini ou des fixtures ne suffisent pas.

| Idee | Composant principal a livrer | Role LLM | Critere de promotion specifique |
|---|---|---|---|
| 1.01 Classification d'echec | signatures puis TF-IDF/logistique; classification phase et cause separees | resume des preuves et explication, abstention | Macro-F1/rappel par cause, couverture-risque et temps de premier diagnostic utile sur depots reserves |
| 1.02 Prediction d'echec pipeline | XGBoost/LightGBM ou logistique calibree, features disponibles au temps t | expliquer le risque deja calcule | PR-AUC, calibration, rappel a budget d'alertes et avance utile sur donnees temporelles |
| 1.03 MTTR | modele de survie/regression avec incidents censures; medianes par groupe en baseline | expliquer intervalle et facteurs, sans inventer une duree | calibration des intervalles et comparaison aux medianes, surtout sur incidents longs |
| 1.04 Flaky tests | regles de sequences repetables, puis classifieur seulement avec positifs et negatifs comparables | expliquer les executions contradictoires | precision/rappel sur tests et environnements reserves, cout des reruns |
| 2.01 Risque d'action | moteur de politique, preconditions et inconnues obligatoires; modeles de risque distincts | rendre lisible le resultat et ses inconnues | aucun risque manquant ne devient une autorisation; politique et erreurs critiques auditees |
| 2.02 Explication RCA | retrieval de preuves, hypotheses tracees, revue humaine; eventuel LLM/RAG | rediger l'explication et separer fait/hypothese | revue aveugle des assertions sourcees et gain de temps d'investigation |
| 2.03 Localisation | pool de candidats auditable et ranking; baseline trace/BM25/heuristique | choix borne, preuves et abstention | campagne gele evaluee contre baselines; route seulement apres le gate fige et revue |
| 2.08 Classement de remediation | catalogue d'actions admissibles, politiques et historique d'issue; jamais patch execute par LLM | comparer uniquement les options autorisees | jugements de pertinence independants, taux d'issue mesure et aucune action interdite |
| 3.01 Risque de deploiement | classifieur calibre, prediction avant release, politique de seuil | explication et checklist de verification | utilite anticipee au-dela des gates existants et cout des faux blocages |
| 3.02 Defect prediction modules | XGBoost/Random Forest contre logistique, split temporel/projet | expliquer les facteurs a verifier | defauts confirmes trouves au meme budget de revue, sans fuite depuis les patches futurs |
| 3.03 Vulnerabilites dependances | SBOM + scanners/advisories + regles de version/politique | expliquer constat scanner et applicability | fixtures de versions, provenance de l'artefact et absence de succes silencieux si scan incomplet |
| 3.04 Configuration drift | diff normalise et regles de configuration; ML non requis au MVP | expliquer les ecarts detectes | detection exhaustive sur changements connus, exclusions documentees et aucun ecart critique masque |
| 4.01 Delai livraison | estimateur de chemin critique puis modele de survie/quantiles | expliquer facteurs et incertitude | calibration par checkpoint et gain contre estimation historique |
| 4.02 Propagation dependances | graphe de pipelines/artifacts avec propagation deterministe | resumer les chemins verifies | chemins exacts contre fixtures et impacts confirmes en integration |
| 4.03 Anomalies precoces | seuils/statistiques puis detecteur multivarie si historique suffisant | contextualiser l'alerte apres detection | precision/recall temporels, avance d'alerte et budget de faux positifs |
| 4.04 Analyse a grande echelle | entrepot/SQL, cohortes et agregats; clustering seulement si question definie | interface en langage naturel sur chiffres calculees | reconciliation des denominateurs, test de charge et requetes reproductibles |

[INTERPRETATION] L'ordre conseille est de livrer d'abord le socle de donnees et de contrats, puis les composants deterministes ou specialises (1.04, 2.01, 3.03, 3.04, 4.02, 4.04), puis les modeles supervises avec donnees disponibles (1.01, 1.02, 1.03, 3.01, 3.02, 4.01, 4.03). Les taches de langage et de preuves (2.02, puis 2.03 et 2.08) viennent avec leurs propres corpus et evaluation. Cet ordre peut changer selon la disponibilite des evenements et des licences; il ne declare pas les composants verifies.

[INCONNU] Aucune precision de metier n'est ici revendiquee pour les 16 idees. Les jeux de donnees publics proposes dans `docs/ARCHITECTURE_HYBRIDE_16_QLORA_20261008.md` restent soumis a inspection des versions, licences, labels, effectifs et fuites avant chaque profil.

## References locales

- Catalogue et specification detaillee des 31 idees: `docs/ideas31/MATRICE.csv` et `docs/hardened/MATRICE_31.md`.
- Architecture hybride initiale des 16 idees: `docs/ARCHITECTURE_HYBRIDE_16_QLORA_20261008.md`.
- Frontiere etat de la localisation 2.03 / route: `training_kaggle/LOCALIZATION_PROFILE_203_INTEGRATION.md`.
