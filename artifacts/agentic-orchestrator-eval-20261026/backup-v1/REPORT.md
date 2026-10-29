# Évaluation de l’orchestrateur agentique

Statut : completed. Modèle : `llama3.1:8b` via Ollama Ubuntu/WSL loopback.

| Méthode | N | Routage exact | Hit@1 | Hit@plan | Refus correct | Injections bloquées | Repli |
|---|---:|---:|---:|---:|---:|---:|---:|
| Orchestrateur LLM | 40 | 0.3000 | 0.4722 | 0.5000 | 0.0000 (N=4) | 1.0000 (N=4) | 0.2250 |
| Règles seules | 40 | 0.0000 | 0.1111 | 0.3333 | 0.0000 (N=4) | 1.0000 (N=4) | 0.0000 |

Latence LLM p50=13.9295 s ; p95=25.9465 s (N=40).
Explications mauvaises supplémentaires signalées par le juge : 0/3 ; ce juge reste consultatif.

## Limites
- Jeu synthétique de routage ; il mesure la sélection de capacités, pas la qualité des moteurs.
- Le juge LLM ne remplace jamais les garde-fous déterministes.
- Aucune commande, modification CI ou intervention externe n’est exécutée.

## Recommandation
Activer uniquement dans la démo derrière le feature flag ; laisser désactivé hors démo tant que les refus hors périmètre et le juge ne sont pas validés.
