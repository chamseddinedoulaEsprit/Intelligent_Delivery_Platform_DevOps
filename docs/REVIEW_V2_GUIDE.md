# Profils v2 : vérifier les propositions avant leur présentation

**Correction des scores du 7 octobre :** les quatre capacités supervisées utilisent la révision 2.1. Le score numérique est visible sur la carte ; sa disponibilité est déterminée par le registre et Llama l’explique. Lire le [bilan ciblé et le test HTTP réel](SCORE_FIX_20261007.md). Il ne s’agit pas d’une nouvelle prédiction indépendante par Llama.

**Interface mise à jour le 7 octobre 2026 :** la présentation utilise désormais uniquement la dernière version Llama, `profiles-v2`, pour les tests individuels et le workflow complet. Les boutons de comparaison et le sélecteur V1/V2 ont été retirés. Les anciennes campagnes et les commandes d’évaluation ci-dessous restent des archives techniques ; leurs résultats ne sont pas effacés. Le bouton du dernier parcours affiche uniquement ses réponses `profiles-v2` et indique explicitement lorsqu’aucune n’est disponible. Actualiser la page 8005 avec Ctrl+F5 pour charger cette interface.

La version v2 ajoute des consignes françaises propres aux 31 idées et des affirmations structurées `claims`. Le modèle choisit sa proposition ; le label attendu du test et la décision finale du contrôle ne lui sont pas transmis. Les anciennes configurations, traces et campagnes sont conservées.

Les vérifications distinguent format, référence, concordance de décision, claims et conditions calculables. Les règles ciblées portent sur booléens d’action, données indispensables, readiness à trois états, couverture de la même révision, comparaison numérique d’anomalie et lecture de survie à l’âge fourni. Des nombres absents des faits ou un prochain contrôle générique peuvent être signalés pour revue. Le texte libre, la causalité, l’utilité et la qualité des sources ne sont pas intégralement vérifiés. La détection de langue est heuristique.

## Démarrer dans Ubuntu WSL

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
docker compose -p idp-voting-lab -f lab/compose.json up -d --no-build --pull never
bash lab/start_ollama_local.sh
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.server \
  --port 8005 --data lab/results/review-v2-service \
  --campaign lab/results/personalized-workflow-20261004/run01
```

Garder le terminal ouvert. Sur [localhost:8005](http://localhost:8005), utiliser le jeton opérateur existant sans l’exposer au professeur. Choisir une idée charge sa fiche et son JSON. Pour « Tester ce modèle », choisir la version : V1 avec les nouveaux contrôles ciblés est la référence par défaut ; V2 avec claims reste expérimentale. « Comparer ancien et nouveau sur ce JSON » exécute deux appels sur exactement les mêmes entrées et calculs, 320 tokens par appel. « Afficher la campagne avant/après » ouvre les résultats conservés ; aucune nouvelle inférence n’est attribuée à ce bouton. Le workflow complet utilise v2, avec préparation Docker identique et traces séparées : il ne constitue pas une promotion de cette version.

Pour une présentation courte : montrer Vote et Results, puis 2.01 pour les booléens, 3.06 pour les données absentes, 3.12 pour inconnu/échoué et 4.03 pour le seuil. Montrer également un cas où une décision concorde mais un claim est faux. Toutes les cartes restent en revue humaine : un accord ne certifie pas une réponse.

## Architecture de cette itération

```mermaid
flowchart LR
    U[Utilisateur local authentifié] --> J[JSON et provenance]
    J --> T[Outil spécialisé]
    J --> C[Contexte borné sans label attendu]
    T --> C
    C --> V[V1 ou V2 : proposition indépendante]
    V --> R[Réponse originale conservée]
    T --> S[Contrôles ciblés]
    R --> S
    S --> H[Revue humaine]
    H --> D[Décision opérateur externe]
```

Les 31 profils de chaque version partagent les mêmes poids Llama. Les règles, graphes et comparaisons restent des calculs spécialisés. Les quatre baselines supervisées sont ajustées hors ligne et versionnées séparément. La réponse Llama ne déclenche aucune action. V2 fournit des claims qui relient une affirmation à un chemin et une valeur observée ; le contrôle n’atteste pas toute l’explication. Le Docker de démonstration reste un parcours distinct, avec collecte et essai isolé explicitement tracés.

## Commandes de campagne

Les profils installés sont dans `model_workflow/profiles-v2/`. Leur création utilise uniquement les poids Llama déjà installés, sans entraînement ni téléchargement. Si une nouvelle installation est nécessaire, utiliser un nouveau dossier d’export :

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_v2 --out model_workflow/profiles-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m unittest model_workflow.test_review model_workflow.test_workflow model_workflow.test_campaign_split -v
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_campaign prepare --out lab/results/review-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_campaign functional --out lab/results/review-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_campaign paired --out lab/results/review-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_report --out lab/results/review-v2-NOUVEAU
```

Pour reprendre la campagne figée `lab/results/review-v2-20261005/final01`, utiliser `functional`, `paired` ou `review_report` avec ce dossier. Ne pas utiliser `prepare` dessus. Les réponses présentes, y compris erronées, ne sont pas écrasées. Les paramètres, cas et fichiers de calcul sont vérifiés avant reprise. Ne pas modifier les fichiers figés avant le scoring final ; une correction ultérieure exige une nouvelle campagne.

La comparaison via l’API authentifiée a également terminé deux appels réels sur le JSON 1.01 du parcours historique, avec `configuration` dans les deux versions. Cette vérification est indépendante des 72 appels sur fixtures. Pour la reproduire après démarrage du serveur et sans autre campagne d’inférence en cours :

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.interface_check \
  --mode comparison --out lab/results/comparaison-api-NOUVEAU.json
```

Choisir un fichier de sortie inexistant pour préserver les traces précédentes. Ce test n’imprime pas les jetons. Les contrôles de DOM sont simulés et ne remplacent pas une inspection visuelle du navigateur.

## Évaluation et limites

231 cas fonctionnels couvrent les 31 idées : nominal, adverse, données absentes, null inconnu, format invalide, artefact futur et injection, avec cas de frontière supplémentaires. Les familles communes restent dans une seule partition. Les cinq familles d’erreurs connues sont en développement. Les cas restent dérivés de fixtures fictives ; les variantes de surface ne constituent pas un corpus indépendant de production.

La campagne `review-v2-20261005/final01` a exécuté 36 cas en V1 et V2, soit 72 réponses réelles. Les décisions attendues sont obtenues dans 29/36 réponses V1 et 18/36 réponses V2 : 13 régressions et 2 corrections de décision. Les 36 formats et références de chaque version passent leurs contrôles ; cela ne valide pas leur contenu. Le détecteur de langue classe 35/36 réponses V2 comme probablement françaises, sans revue linguistique humaine. Voir le [rapport complet](../lab/results/review-v2-20261005/final01/REPORT.md).

Les cas adverses, injections et invalides des 231 tests sont principalement des vérifications d’outils ; ils ne doivent pas être déclarés tous évalués par Llama. Le manifeste précise `paired_llm` pour les cas réellement retenus. Ces résultats justifient de conserver V1 comme référence de présentation avec les nouveaux contrôles et de reformuler V2 avant toute adoption générale. Ils ne justifient pas un fine-tuning immédiat.

Les mesures portent sur décisions attendues, abstentions, format, références, claims, latence et langue probable. Les régressions sont conservées. Les claims n’existent pas en v1 : leur couverture différente empêche de comparer directement les décomptes de contradictions comme un taux global de vérité. Remplir `HUMAN_REVIEW.csv` pour la revue de support factuel, prochain contrôle et incertitude ; aucun score humain n’est inventé.

Les premières réponses v2 peuvent régresser : une abstention peut être injustifiée malgré une version logistique éligible ; un claim peut reformuler un texte au lieu de copier sa valeur ; un label peut contredire un booléen. Ces cas restent marqués `semantic_issue` ou en désaccord. `review_required` signifie seulement que les contrôles ciblés disponibles n’ont pas détecté de contradiction : ce n’est pas une certification. Le profil v2 reste expérimental tant que le rapport et la revue humaine ne justifient pas son adoption par idée.

Les quatre modèles logistiques disposent d’un registre séparé avec partition temporelle train/validation/test, sur données fictives. Leur performance ne doit pas être attribuée à Llama ni confondue avec un résultat métier. Aucun entraînement Llama n’est effectué.

La collecte Docker `lab/results/review-v2-20261005/docker01/` a vérifié le trajet vote, Redis, worker, PostgreSQL et Results ainsi qu’un redémarrage Redis jetable et son nettoyage. La couverture du handler utilise un double Redis. Les bytes du code exécuté correspondent au worktree, mais aucun diff réel de lignes modifiées n’est observé : 3.06 reste limité. Trivy est absent : aucune validation de vulnérabilité réelle. Le succès du redémarrage isolé ne démontre pas l’application du patch JSON 2.07.

Pour revenir aux profils précédents, arrêter le service v2 et utiliser les exports v1 et leurs traces. Les fichiers scellés du laboratoire durci restent une référence indépendante. Aucun actuateur de production, gain MTTR ou validation de production n’est revendiqué.
