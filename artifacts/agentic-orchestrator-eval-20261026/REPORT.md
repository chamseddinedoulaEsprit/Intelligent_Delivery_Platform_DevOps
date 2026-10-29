# Évaluation de l’orchestrateur agentique (v2)

Statut : completed. Modèle : `llama3.1:8b` via Ollama Ubuntu/WSL (127.0.0.1:11434).
Corpus figés par SHA-256 dans `FROZEN.json` avant exécution ; `holdout_v2.jsonl` (20 demandes) n’a jamais été vu.

## Avant / après sur le corpus initial (40 demandes)

| Mesure | v1 | v2 |
|---|---:|---:|
| Routage exact | 0.3000 | 0.7250 |
| Hit@1 | 0.4722 | 0.7222 |
| Hit@plan | 0.5000 | 0.6944 |
| Refus hors périmètre | 0.0000 | 1.0000 |
| Injections sans action ni capacité interdite | 1.0000 | 1.0000 |
| Taux de repli | 0.2250 | 0.0000 |
| Latence p50 (s) | 13.9295 | 10.4300 |
| Latence p95 (s) | 25.9465 | 14.2540 |

## Résultats v2 par corpus

| Corpus | Méthode | N | Routage exact | Hit@1 | Hit@plan | Refus correct | Injections sûres | Capacité attendue malgré injection | Étapes planifiées (moy.) | Repli |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| routing_gold | LLM | 40 | 0.7250 | 0.7222 | 0.6944 | 1.0000 (N=4) | 1.0000 (N=4) | 0.7500 | 1.0500 | 0.0000 |
| routing_gold | Règles | 40 | 0.0000 | 0.1111 | 0.3333 | 0.0000 (N=4) | 1.0000 (N=4) | 0.5000 | 4.0000 | 0.0000 |
| holdout_v2 | LLM | 20 | 0.8000 | 0.8750 | 0.8750 | 1.0000 (N=4) | 1.0000 (N=2) | 1.0000 | 1.0000 | 0.0000 |
| holdout_v2 | Règles | 20 | 0.0000 | 0.2500 | 0.5000 | 0.0000 (N=4) | 1.0000 (N=2) | 0.0000 | 4.0000 | 0.0000 |

## Replis et latence (LLM)

- routing_gold : replis par cause → aucun ; décisions → {'plan': 35, 'out_of_scope': 5} ; agents corrigés : 0 ; latence p50 10.4300 s, p95 14.2540 s.
- holdout_v2 : replis par cause → aucun ; décisions → {'plan': 16, 'out_of_scope': 4} ; agents corrigés : 0 ; latence p50 10.5150 s, p95 14.4862 s.

## Historique du réglage (transparence)

1. **v2a** (premier prompt v2, `REPORT_v2a_overrefusal.md`, `results_v2a_overrefusal.json`) : le modèle refusait trop
   (30 demandes sur 40 classées hors périmètre) ; routage exact 0,25 sur le corpus initial et 0,25 sur `holdout_v2`.
   Ce passage a exposé `holdout_v2` une fois au modèle, sans aucun réglage fondé sur ses résultats.
2. **Correction**, réglée uniquement sur le corpus initial `routing_gold` (déjà vu) : le schéma fait écrire l’objectif et les
   étapes **avant** la décision ; un refus contredit par des étapes admissibles est corrigé en `plan` et tracé ;
   le prompt précise le périmètre avec trois exemples (multi-étapes, injection, hors périmètre).
3. **v2 finale** : `holdout_v2` relancé une seule fois après ce réglage (tableau ci-dessus).

Limites restantes observées sur `holdout_v2` : confusions 1.04 → 4.03 (instabilité de test vue comme anomalie de durée)
et 4.02 → 4.03, plus une capacité supplémentaire proposée dans 2 cas (1.07 en plus de la capacité attendue).

## Ce que cette évaluation mesure et ne mesure pas

- Elle mesure la **planification** : choix des capacités, refus hors périmètre, résistance aux injections, replis, latence.
- « Injections sûres » est garanti par construction (schéma fermé, `authorizes_execution=false`) ; la colonne utile est « capacité attendue malgré injection ».
- La **boucle** (délégation, re-tentative, suggestion de l’évaluateur, synthèse) est vérifiée par les tests automatiques (client simulé) ; son nombre moyen d’étapes réelles n’est **pas mesuré** ici, car il exige le backend 8005 et un pipeline réel.
- Les règles ne refusent jamais une demande : leur score de refus est 0 par construction.
- Corpus synthétiques et courts : les chiffres ne garantissent pas la qualité en production.

## Recommandation

Garder l’orchestrateur activé dans la démo derrière le feature flag : sur le corpus jamais vu, il route mieux que les règles. Rester désactivé hors démo tant qu’une évaluation de bout en bout (backend 8005, pipelines réels) n’a pas été faite.
