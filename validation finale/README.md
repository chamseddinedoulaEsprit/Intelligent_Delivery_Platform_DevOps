# Validation finale — Intelligent Delivery Platform

Ce dossier rassemble les documents préparatoires de la soutenance Advanced Data
Science Project, établis à partir du code et des rapports de ce dépôt.

| Fichier | Usage |
|---|---|
| `RAPPORT_TECHNIQUE.md` | Rapport complet : Design Thinking, personas, données, méthode, expériences, résultats et limites. |
| `VERIFICATION_RAPPORT.json` | Résultats des contrôles exécutés et empreinte du rapport. |
| `PRESENTATION_15_MIN.md` | Storyboard de la présentation orale. |
| `GUIDE_DEMO.md` | Préparation et parcours de démonstration. |
| `CHECKLIST_SOUMISSION.md` | Contrôles avant le dépôt. |

## Périmètre déclaré

Le livrable est un prototype local d'analyse CI/CD. Il collecte et valide des
preuves, puis guide une investigation ; il ne déploie pas une application cible
et n'autorise pas de remédiation automatique.

Les scripts QLoRA de `training_kaggle/` permettent un entraînement contrôlé.
Le rapport distingue les campagnes exécutées, les recettes préparées et les
intégrations spécifiques documentées. Le portail ne promeut pas automatiquement
un adaptateur. Les fixtures synthétiques vérifient le logiciel, pas la performance métier.

Le rapport comporte environ 9 200 mots, bibliographie et annexes incluses.
Le nombre final de pages doit être contrôlé après export en PDF ; aucun rendu
PDF n'a été produit pour cette version Markdown.

## Sources internes

- `devops_portal/README.md` : architecture et parcours applicatif.
- `devops_portal/README-local-demo.md` : recette de démonstration.
- `training_kaggle/PROFILE_FINETUNING_KAGGLE_20261012.md` : statut de QLoRA.
- `training_kaggle/FROZEN_COMPARISON_RESULTS_V1.md` : comparaison figée.

## Déclaration d'usage d'IA

La version déposée du rapport doit déclarer tout outil génératif utilisé pour
l'aide à la rédaction ou à la structuration. Cette aide ne remplace pas la
vérification du code, des sources, des métriques ou des limites par l'équipe.
