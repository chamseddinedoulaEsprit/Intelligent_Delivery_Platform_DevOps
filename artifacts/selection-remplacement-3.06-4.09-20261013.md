# Analyse des remplacements de 3.06 et 4.09 — 13 octobre 2026

## Périmètre vérifié

[FAIT] La liste backup a été retrouvée dans
`model_workflow/profiles-v21/manifest.json`. Elle contient 15 idées :
1.07, 1.09, 1.08, 2.07, 2.06, 2.11, 2.04, 2.09, 2.14, 3.05, 3.12,
3.06, 4.05, 4.09 et 4.10. Les profils 3.06 et 4.09 sont les deux profils
abandonnés et ne sont pas proposés comme remplacements.

[FAIT] Les registres consultés sont `model_workflow/profiles-v21/manifest.json`,
`training_kaggle/selected-campaign-registry-real-v3-20261012.json`, les
rapports sous `artifacts/` et les documents `docs/`. Le registre indique un
corpus admis uniquement pour 1.07, 3.05 et 4.03/4.04 dans le périmètre
historique ; les autres backups n'ont pas de corpus admis.

## Test éliminatoire

Les critères A–D sont appliqués strictement. A signifie qu'un outil exact du
profil produit déjà la décision ou le calcul demandé. B exige une entrée
réellement non structurée/ambiguë. C exige un dataset public identifié,
licencié et déjà vérifiable. D exige une partition test indépendante.

| Idée backup | A | B | C | D | Verdict | Motif principal | Score /25 |
|---|---|---|---|---|---|---|---:|
| 1.07 Recherche d'incidents similaires | NON | OUI | À vérifier | À vérifier | rejetée | Le dépôt fournit déjà une recherche TF-IDF ; le corpus GitBugs vérifié a 191 train, sous le seuil 200. | 13 |
| 1.09 Recherche du commit suspect | NON | OUI | NON vérifié | NON vérifié | rejetée | Le classement est déjà une méthode déterministe de candidats ; aucun corpus public admis trouvé. | 10 |
| 1.08 Recommandation de correction | NON | OUI | NON vérifié | NON vérifié | rejetée | La récupération de runbooks est déjà l'algorithme du profil ; aucun corpus public compatible identifié. | 10 |
| 2.07 Simulation d'action à blanc | NON | OUI | NON vérifié | NON vérifié | rejetée | L'application de remplacements et assertions est exacte et déterministe ; pas de dataset public admis. | 9 |
| 2.06 Estimation du succès d'un rollback | NON | OUI | NON vérifié | NON vérifié | rejetée | Le profil définit déjà une régression logistique spécialisée ; résultats de rollback publics suffisants non trouvés. | 9 |
| 2.11 Apprentissage des choix humains | OUI* | OUI | NON vérifié | NON vérifié | à vérifier | C'est le backup où un modèle pourrait apprendre une préférence humaine, mais aucun corpus public annoté et licencié n'est admis dans le dépôt. | 15 |
| 2.04 Seuil d'approbation humaine | NON | OUI | NON vérifié | NON vérifié | rejetée | La politique de seuil est une règle explicite ; données publiques de décisions humaines absentes. | 8 |
| 2.09 Garde-fous d'automatisation | NON | OUI | NON vérifié | NON vérifié | rejetée | Les règles de garde-fou sont exécutables exactement ; violations publiques étiquetées non admises. | 9 |
| 2.14 Journal d'audit des actions | NON | NON | NON vérifié | NON vérifié | rejetée | L'audit append-only est une propriété mécanique du journal, sans besoin démontré d'un modèle. | 6 |
| 3.05 Mauvaises configurations IaC | NON | OUI | OUI | À vérifier | rejetée comme remplacement | Fixtures Checkov publiques, mais l'analyseur de règles produit déjà la décision exacte ; le corpus est 18/13/2 et sous le seuil train. | 14 |
| 3.12 Préparation au rollback | NON | OUI | NON vérifié | NON vérifié | rejetée | L'état readiness est une machine à états explicite ; aucun corpus public de décisions de rollback admis. | 9 |
| 4.05 Dépassement SLA | NON | OUI | NON vérifié | NON vérifié | rejetée | Le profil possède déjà une prévision déterministe ; aucune série SLA publique admissible vérifiée. | 10 |
| 4.10 Impact d'incident | NON | OUI | NON vérifié | NON vérifié | rejetée | Le graphe d'impact/ownership est calculé par relations explicites ; aucun corpus incident public annoté admis. | 11 |

`*` Pour 2.11, « OUI » signifie que le modèle pourrait avoir un rôle
non-trivial en théorie ; ce n'est pas une preuve de dataset disponible.

Les scores sont des jugements [INTERPRÉTATION] et ne remplacent pas les
critères éliminatoires. Toute mention « NON vérifié » est [FAIT] au sens
suivant : aucune preuve admissible n'a été trouvée dans le dépôt lors de cette
analyse ; ce n'est pas la preuve qu'aucun dataset n'existe dans le monde.

## Données et faisabilité des candidats sérieux

### 1.07 — recherche d'incidents similaires

[FAIT] Le corpus GitBugs présent indique 191 exemples train, 51 validation et
64 test, sous licence CC-BY-4.0, avec liens de doublons publiés. Il est donc
inférieur au seuil demandé de 200 train et ses limites déclarées incluent des
liens positifs construits par publication, des négatifs non validés humainement
et une possible contamination du pré-entraînement.

[INTERPRÉTATION] Baseline : recherche TF-IDF/BM25 temporelle. Métriques :
Recall@k/MRR sur liens publiés, validité des citations et taux d'abstention.
Un LoRA 1.5B tiendrait sur T4 ; préparation déjà disponible, entraînement
probablement court. La valeur produit est directe pour la recherche d'incidents
similaires, mais le seuil de taille et le test A empêchent sa retenue selon la
règle actuelle.

### 2.11 — apprentissage des choix humains

[FAIT] Aucun chemin de dataset public licencié et annoté pour 2.11 n'a été
trouvé dans le dépôt. Taille train/val/test, licence et partition par projet
sont donc [INCONNU].

[INTERPRÉTATION] Baseline possible : fréquence par type d'action ou modèle
logistique. Métrique : exactitude/F1 et calibration sur une partition par
équipe/projet. Faisabilité LoRA probable si au moins 200 décisions humaines
réelles sont admises ; le temps de préparation est actuellement inconnu.
La valeur produit serait élevée pour prioriser les choix d'opérateurs, mais
la qualité humaine et la confidentialité sont des préconditions.

### 3.05 — contrôle de contraste

[FAIT] Checkov fournit des fixtures Apache-2.0, 18 train, 13 validation et 2
test dans le corpus v2. Le résultat est déjà calculé par des règles IaC
déterministes ; il ne satisfait donc pas le test A et reste trop petit.

## Recommandation

[INTERPRÉTATION] Aucune idée backup ne satisfait simultanément A, B, C et D
avec des preuves disponibles aujourd'hui. Il n'est donc pas justifié de
retenir deux remplacements maintenant.

Si une campagne de vérification de données est autorisée, les deux candidats
à examiner en premier sont :

1. **2.11 — Apprentissage des choix humains** : rechercher un dataset public
   d'actions DevOps annotées par des humains ; vérifier licence et anonymisation
   ; imposer au moins 200 décisions train ; partitionner par projet/équipe ;
   mesurer F1, calibration et abstention contre une fréquence/logistique.
2. **1.07 — Recherche d'incidents similaires** : compléter ou remplacer le
   corpus GitBugs pour dépasser 200 train ; conserver les liens publiés comme
   labels faibles ; séparer les projets ; comparer TF-IDF/BM25 à un modèle
   sémantique ; mesurer Recall@k/MRR et citations.

Ces deux lignes sont des candidats [INTERPRÉTATION] « à vérifier », pas des
choix retenus. 1.07 échoue déjà au seuil de 200 train dans le corpus local.

**Réserve : 4.10 — cartographie d'impact d'incident**, seulement si un corpus
public d'incidents avec graphes d'ownership et cibles vérifiables est trouvé.
À défaut, elle est rejetée comme les autres.

## Ce qui manque avant tout démarrage

- une source publique précise et sa licence pour 2.11 (et éventuellement 1.07) ;
- au moins 200 exemples train après filtrage ;
- partitions par dépôt/projet et un test indépendant ;
- règles de déduplication et manifeste SHA256 ;
- validation que les cibles ne sont ni générées ni réécrites par un LLM ;
- accès Kaggle et GPU T4/P100 pour le notebook ;
- token GitHub uniquement si une API publique est nécessaire, avec limites et
  provenance journalisées ;
- aucune modification de l'application avant validation du choix.

Statut : [FAIT] analyse terminée ; [INTERPRÉTATION] aucun remplacement retenu ;
[INCONNU] datasets complémentaires à rechercher. Aucun corpus ni entraînement
n'a été lancé.
