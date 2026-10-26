# Rapport de décision

## Décision

**VALIDABLE POUR APPLICATION APRÈS APPROBATION DU DIFF.**

Le correctif testé conserve l’architecture globale et ajoute une intervention bornée des quatre modèles Ollama Ubuntu dans deux points de décision existants : le planificateur de la console et le conseil de priorité du Supervisor.

## Garanties vérifiées

- Les 16 capacités correspondent exactement à la capture fournie.
- Chaque capacité est rattachée à un seul BO et à un seul profil Ollama.
- Un profil ne peut ni ajouter un identifiant, ni accéder aux capacités d’un autre BO.
- Dans le Supervisor, les modèles ne changent pas la priorité relative entre BO ; ils réordonnent seulement les capacités de leur BO.
- Les moteurs déterministes, ML, statistiques, graphes, OSV, diff et chemin critique restent inchangés et conservent l’autorité sur les calculs.
- Une réponse invalide, absente ou expirée produit un repli déterministe.
- `authorizes_execution` reste toujours faux.
- Le backend 8005, les 16 analyseurs, le runner, les modèles de données et les migrations ne sont pas modifiés.
- L’URL Ollama acceptée est strictement une boucle locale HTTP sur le port 11434.

## Vérifications réelles

- Quatre tags présents avec les identifiants attendus.
- Quatre inférences réelles acceptées, une par profil.
- 357 tests : 356 réussis, 1 ignoré, 0 échoué.
- Aucune migration générée.
- Diff : 8 fichiers, 184 insertions, 25 suppressions.
- SHA-256 du diff : `139c2338c00302dcb73c1330d39bbe13b6d7dd44210582099a13730f36bcee1c`.
- `git apply --check --whitespace=error-all` : réussi.

## Limites

Les modèles interviennent dans la sélection et la priorité consultatives. Ils ne remplacent pas les mesures, ne prouvent pas une cause et ne déclenchent aucune remédiation. Le chargement séquentiel de plusieurs modèles de 2,5 Go peut ajouter de la latence ; chaque profil est limité à un appel et à 30 secondes, avec repli déterministe.

Le portail principal n’a pas été modifié. Les changements ont été appliqués et testés uniquement dans `artifacts/adsp-prototype-validation-final/demo/`.
