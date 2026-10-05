# Présenter les 31 modèles personnalisés

**Extension du 5 octobre :** l’interface conserve V1 et ajoute V2 expérimentale, les contrôles sémantiques et la comparaison sur un même JSON. Lire le [guide V1/V2](REVIEW_V2_GUIDE.md). Les résultats du 4 octobre ci-dessous restent historiques.

Cette nouvelle interface est distincte du laboratoire durci sur le port 8003. Elle utilise **31 modèles nommés dans Ollama**, un par idée, avec des rôles et consignes différents. Ces modèles partagent les poids préentraînés de `llama3.1:8b`. Leur personnalisation est une configuration, pas un fine-tuning ni une preuve d’expertise. Les profils exportés et leurs empreintes sont dans [model_workflow/profiles](../model_workflow/profiles/manifest.json).

Le modèle produit désormais **sa propre proposition**. Le programme ne lui fournit pas la décision finale du calcul spécialisé et ne lui impose pas de la recopier. Il reçoit les observations, les données calculées, les manques et la provenance. Le programme compare ensuite sa réponse au calcul spécialisé ; un désaccord reste visible et nécessite une revue humaine. Le modèle ne commande aucun outil shell ou actuateur.

Les algorithmes spécialisés restent nécessaires : calcul de graphes, politiques, comparaison de configurations, statistiques et quatre modèles logistiques hors ligne. Ces quatre modèles sont ajustés séparément sur des historiques fictifs explicitement identifiés. Le LLM les interprète sans inventer leurs calculs.

## Démarrage dans Ubuntu WSL

Depuis PowerShell, entrer dans Ubuntu avec `wsl -d Ubuntu`. Exécuter ensuite dans bash :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
docker compose version
docker compose -p idp-voting-lab -f lab/compose.json up -d --no-build --pull never
bash lab/start_ollama_local.sh
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.profiles
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.server \
  --port 8005 --campaign lab/results/personalized-workflow-20261004/run01
```

Garder le terminal du serveur ouvert, puis ouvrir [localhost:8005](http://localhost:8005). Copier le jeton **opérateur** du fichier `lab/results/hardened-service/auth.json` dans le champ d’accès. Il n’est pas enregistré dans le navigateur. Ne pas montrer ce jeton dans la présentation. Si ce fichier n’existe pas, le service crée ses comptes dans `lab/results/personalized-service/auth.json`.

Le moteur Docker utilisé est celui d’Ubuntu WSL. L’environnement Python est `.venv-wsl/bin/python`. Aucun appel Windows `npipe`, environnement Python Windows ou backend Hyper-V n’est requis par ce parcours.

## Résultats réellement exécutés le 4 octobre 2026

La [campagne conservée](../lab/results/personalized-workflow-20261004/run01/REPORT.md) contient **31 réponses Ollama réelles**, 27 concordances avec les contrôles et **4 désaccords**, sans blocage d’inférence. Les désaccords concernent 2.01, 3.06, 3.12 et 4.03. Ils sont explicitement analysés ; aucune réponse erronée n’a été remplacée par celle de l’outil. Ces effectifs ne constituent pas une mesure statistique de précision.

Le trajet complet Docker a réussi avant et après les probes. Un redémarrage Redis jetable a été vérifié séparément, avec nettoyage. Les 31 rôles installés correspondent aux profils exportés. Les 38 fichiers scellés de l’ancienne version sont inchangés.

Onze tests logiciels passent. Les vérifications HTTP couvrent la page, le catalogue, les JSON prêts, le refus d’accès anonyme, le refus d’exécution pour un lecteur et les IDs invalides. Cinq contrôles de DOM simulé couvrent la sélection, le JSON modifié, les secrets en mémoire, les désaccords et le changement de provenance ; ils ne remplacent pas un audit dans un vrai navigateur. Une inférence supplémentaire 1.01 via l’API a terminé avec `configuration`, en accord avec le contrôle. Ses traces sont dans `lab/results/personalized-workflow-20261004/interface-live-test.json`.

Le scanner réel et le diff des lignes modifiées restent manquants. Les historiques prédictifs restent fictifs. Ce niveau est une simulation de laboratoire exécutée, pas une validation de production ou de gains métier.

## Démonstration devant le professeur

1. Se connecter et cliquer sur **Afficher le dernier parcours** pour présenter les résultats déjà exécutés, sans les attribuer à une nouvelle exécution.
2. Choisir une idée : sa fonction, son rôle, sa place prévue dans le workflow, son modèle nommé et son JSON sont chargés immédiatement. Le JSON indique ses sources et peut être modifié.
3. Cliquer sur **Tester ce modèle** pour une nouvelle inférence. **Charger un exemple fictif** permet de présenter un cas synthétique, notamment quand le scan ou le diff réel manque ; **Restaurer le JSON du parcours** revient aux observations de la campagne. Les quatre baselines peuvent tester des features fictives modifiées avec leur version locale enregistrée ; une autre version sans registre éligible donne `needs_data`. Leur usage reste limité aux fixtures, jamais présenté comme une prédiction opérationnelle validée.
4. Ouvrir [Vote](http://localhost:18080) et [Results](http://localhost:18081) pour voir le trajet applicatif.
5. Cliquer sur **Lancer le workflow complet** pour une nouvelle campagne : collecte Docker, trajet applicatif, tests du handler, essai Redis isolé, panne Redis `db=42` dans un conteneur jetable, préparation des données et 31 inférences séquentielles.
6. Lire les propositions et les contrôles séparément. Déplier les requêtes/réponses, observer les désaccords et exporter le JSON. L’annulation est coopérative entre opérations ; un appel modèle en cours conserve son délai maximal de 120 secondes.

Les phases CI sont **rejouées en simulation** après préparation des observations du laboratoire. Ce parcours n’est pas encore un connecteur CI déclenchant les modèles au moment réel d’un commit ou d’un déploiement. Les liens entre certaines idées transmettent les propositions précédentes, marquées comme suggestions non vérifiées, jamais comme faits.

La panne Redis est injectée dans un conteneur de probe jetable : l’interface Vote principale reste disponible. Il est donc normal que son écran ne devienne pas rouge pendant le diagnostic. Les traces du probe, les propositions des modèles et les résultats applicatifs sont des vues complémentaires. Les 31 appels sont séquentiels et peuvent prendre plusieurs minutes ; préparer le parcours avant le cours, puis utiliser le rapport conservé et quelques tests individuels pour une présentation courte.

```mermaid
flowchart LR
  V[Vote] --> R[Redis] --> W[Worker] --> P[PostgreSQL] --> S[Results]
  V --> C[Collecte Docker et probe isolé]
  C --> D[Observations réelles et provenance]
  F[Historiques fictifs identifiés] --> I[Entrées par idée]
  D --> I
  I --> T[Outil spécialisé]
  I --> M[Profil Ollama personnalisé]
  T -->|Données calculées, décision finale omise| M
  M --> O[Proposition propre du modèle]
  T --> Q[Comparaison séparée]
  O --> Q
  Q --> H[Revue humaine]
```

## Lecture honnête des résultats

- `protocol_valid` : JSON, référence et décision admissible ; concordance avec le calcul spécialisé. Ce n’est pas une preuve de justesse de l’explication.
- `disagrees` : réponse structurée, mais décision différente du contrôle. Aucune correction silencieuse.
- `blocked` : erreur d’entrée, serveur, délai, troncature ou format ; réponse brute conservée lorsqu’elle existe.
- `needs_data` : décision possible du modèle ou de l’outil, distincte du statut d’exécution.
- `source_scope` : observation réelle, source mixte, fixture fictive ou source réelle manquante.
- `authorizes_execution: false` : aucune de ces propositions n’autorise une opération.

Le schéma JSON borne les décisions, la référence et la taille des textes. La référence identifie le contexte fourni ; elle ne prouve pas sa vérité. Une réponse peut être en anglais malgré la consigne française, ou interpréter incorrectement un manque de données. La revue sémantique reste nécessaire.

Le parcours applicatif et le redémarrage d’un Redis jetable sont deux preuves distinctes. Le succès de la simulation JSON 2.07 ne démontre pas une correction effective de l’application. Le scanner Trivy et sa base ne sont pas installés ; 3.03 reçoit un manque réel, pas un faux rapport sain. La couverture du handler utilise un double Redis ; le diff des lignes exécutables réellement modifiées manque pour 3.06. Les candidats de commits et la chronologie CI restent illustratifs.

## Exécution reproductible hors interface

Utiliser un **nouveau dossier** à chaque préparation ; les précédents sont conservés :

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m unittest model_workflow.test_workflow -v
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.runtime prepare \
  --out lab/results/personalized-workflow/demo-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.runtime run \
  --out lab/results/personalized-workflow/demo-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.report \
  --out lab/results/personalized-workflow/demo-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.verify \
  --out lab/results/personalized-workflow/verification-NOUVELLE
```

`run` reprend une campagne interrompue sans réexécuter ni écraser les résultats déjà présents, y compris les erreurs. Modifier les entrées ou les profils après préparation interdit la reprise. Les rapports HTTP sont conservés sous `lab/results/personalized-service/campaigns/<job_id>/` ; les campagnes CLI restent dans leur dossier propre. Éviter de lancer simultanément une campagne CLI et une campagne HTTP : chaque service a un worker, mais il n’existe pas de verrou interprocessus sur Ollama.

Pour revenir à l’interface précédente, arrêter ce serveur avec Ctrl+C et utiliser le port 8003. Aucun fichier scellé de cette version n’a été remplacé. Les nouvelles configurations Ollama peuvent coexister avec Llama et Qwen existants. Aucun téléchargement automatique ou changement global de la machine n’est effectué.

La création de profils à partir d’un modèle installé utilise l’[API officielle Ollama create](https://docs.ollama.com/api/create), avec `from`, `system` et `parameters`. Ce mécanisme ne constitue pas un entraînement des poids.
