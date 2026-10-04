# Architecture et maturité — 4 octobre 2026

**Badge global : laboratoire local durci, partiellement évalué.** Les 31 objectifs correspondent à 31 contrats spécialisés. Llama 3.1 8B est partagé ; aucun fine-tuning Llama n'est effectué. Les quatre modèles logistiques constituent des artefacts séparés.

```mermaid
flowchart LR
  U[Professeur / opérateur] --> UI[Interface 8003\nLABORATOIRE]
  UI --> AUTH[Jeton et rôle\nTESTÉ LOGICIELLEMENT]
  AUTH --> V[Contrats stricts\n31 entrées et décisions]
  V --> J[File bornée\nSQLite / un worker]
  J --> T[Outils spécialisés\n31 prototypes]
  H[Historique fourni\nNON ATTESTÉ] --> OFF[Entraînement hors ligne\n4 baselines]
  OFF --> REG[Registre versionné\nFIXTURES ÉVALUÉES]
  REG --> T
  T --> R[Résultat calculé\nauthorizes_execution=false]
  R --> A[A : explication Llama optionnelle\nINFÉRENCE]
  A --> C[Validation schéma / référence / décision]
  C --> HUM[Revue humaine\nENCORE NÉCESSAIRE]
  R --> UI
  C --> UI
  J --> DB[(Événements nettoyés\nprovenance / tâches)]
  CI[CI externe\nÀ INTÉGRER] -.-> V
```

Les traits pleins indiquent un chemin implémenté localement ; ils ne prouvent pas la qualité métier. Les pointillés désignent une intégration future. Le registre n'entraîne rien lors d'une requête. Les fixtures ne peuvent pas transformer un modèle en version de production.

## Deux intégrations Llama distinctes

```mermaid
sequenceDiagram
  participant O as Orchestrateur A
  participant T as Outil spécialisé
  participant L as Llama partagé
  participant H as Opérateur
  O->>T: JSON validé
  T-->>O: Calcul, limites, décision
  O->>L: Rôle propre à l'idée + enveloppe sourcée
  L-->>O: decision, evidence_id, summary, next_check
  O->>O: Schéma, référence, concordance
  O-->>H: Calcul et réponse conservés séparément
```

Dans la nouvelle API, A explique directement un résultat précalculé. Le protocole historique à outil unique et deux appels reste conservé dans `delivery_agents/runtime.py` ; le prompt d'images précédent décrit cette version historique.

```mermaid
flowchart LR
  V[Vue de diagnostic figée] --> B[B : Llama adaptatif\nÉVALUATION LIMITÉE]
  B --> AL[Liste autorisée\narguments / budget / délai]
  AL --> LOG[Logs]
  AL --> TEST[Tests]
  AL --> DIFF[Diff et configuration]
  AL --> SVC[État des services]
  AL --> HIST[Recherche historique]
  LOG --> E[Registre des observations consultées]
  TEST --> E
  DIFF --> E
  SVC --> E
  HIST --> E
  E --> B
  B --> JSON[Catégorie / références / résumé\nmanques / prochain contrôle]
  JSON --> VAL[Validation puis revue humaine]
```

B n'accède qu'à des fichiers de vue autorisés. Les labels du contrôleur, le shell et les actuateurs restent inaccessibles. Quatre appels d'outils au maximum dans cette campagne, contexte en octets borné, timeout global et réponse tronquée rejetée. La collecte fixe consulte six sources avant une seule interprétation Llama. Une sortie peut respecter le protocole tout en étant factuellement fausse : cela s'est produit dans les traces.

## Données et exécution Docker

```mermaid
flowchart LR
  V[Vote] --> R[(Redis)] --> W[worker] --> P[(PostgreSQL)] --> RES[Results]
  V --> COL[Collecteur opérateur\nEXÉCUTÉ]
  R --> COL
  W --> COL
  P --> COL
  COL --> STORE[(Événements et provenance\nLABORATOIRE)]
  STORE --> TOOLS[Entrées réelles limitées\n2.07 / 3.05 / 3.06]
  TRIVY[Trivy + base\nBLOQUÉ : ABSENTS] -.-> GATE[3.03]
  CTRL[Contrôleur opérateur] --> ISO[Redis jetable\nrestart EXÉCUTÉ]
  CTRL --> ROLL[Release trial puis image initiale\nrollback EXÉCUTÉ]
```

L'essai isolé 2.07 redémarre un processus Redis jetable avec privilèges minimaux ; il ne simule pas tous les effets applicatifs. La simulation JSON reste une sous-fonction distincte. Le rollback Voting App a été vérifié séparément par le trajet complet. Aucun lien ne permet à Llama de déclencher ces contrôleurs.

## Badges par capacité

La [matrice exhaustive](MATRICE_31.md) est la source des badges individuels :

- **Utilisable au laboratoire** : comportement explicite et périmètre restreint, bénéfices non mesurés.
- **Candidate au pilote en lecture seule, sous conditions** : outil consultatif envisageable après validation des sources, utilisateurs et contrôles d'accès du pilote ; aucune autorisation de déploiement externe.
- **Données ou validations insuffisantes** : modèles supervisés, prévisions, recherche et autres capacités dépendant de données ou de revue manquantes.
- **Reformuler** : noms promettant plus que l'implémentation démontrée, notamment cause confirmée, commit coupable ou simulation générale.

Tous les agents demeurent **partiellement évalués** au sens métier. Cinq cas fonctionnels par idée ne permettent pas d'apposer « validé en production ».
