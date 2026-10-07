# Présentation des pipelines des 31 idées

La page locale `http://localhost:8005/` contient désormais une architecture par idée. Recharger avec **Ctrl+F5**, se connecter puis sélectionner une idée.

## Parcours de présentation

1. Montrer le badge sélectionnée/secours, le moment d’intervention et la fonction.
2. Parcourir les six étapes : entrée JSON et tâche, validation, calcul spécialisé, message Llama, réponse et contrôles, revue humaine.
3. Consulter le placement CI/CD prévu, représenté avec une bordure en pointillés.
4. Lire les décisions possibles et leurs significations, puis les champs de sortie. Les décisions de l’outil et les états de revue Llama sont distincts.
5. Ouvrir les gabarits des messages. Ils sont explicatifs, sans prétendre à une exécution.
6. Modifier le JSON ou conserver celui du parcours, puis tester le modèle.
7. Dans le résultat, ouvrir « Voir le pipeline exécuté, ses messages et ses résultats » : état de chaque étape, provenance, données calculées, requête Ollama réelle, réponse brute, proposition et vérifications.

Les tableaux et schémas ne déclenchent aucune inférence. Le bouton de test conserve son fonctionnement actuel. L’affichage utilise des nœuds texte pour les données non fiables.

## Sources et maintenance

`model_workflow/build_pipeline_view.py` extrait les 31 identifiants et méthodes de `delivery_agents/catalog.py`, les décisions et champs de sortie de `platform_lab/contracts.py`, les caractéristiques numériques de `delivery_agents/operations.py`, et les règles actuelles de `model_workflow/review_v21.py`. Les contraintes de décision sont documentées à partir de `model_workflow/idea_revisions.py`. Le placement métier provient de la fiche chargée par l’API.

Les composants d’affichage sont `model_workflow/pipeline_view.js` et `model_workflow/pipeline_view.css`. Ils sont intégrés au HTML pour préserver le service local et sa politique de sécurité, sans dépendance CDN. Après modification des contrats ou composants :

```powershell
python -m model_workflow.build_pipeline_view
python -m model_workflow.check_latest_ui
```

La version actuelle du service effectue le calcul avant un appel de revue Ollama. La documentation ne reprend pas l’ancien protocole à deux appels d’outil. Les quatre scores logistiques utilisent le registre de modèles entraînés séparément ; Llama n’est pas entraîné dans ce parcours.

## Vérifications du 7 octobre 2026

- 12 contrôles DOM simulés réussis, dont la sélection des 31 architectures, la conservation des entrées JSON, la description de toutes les décisions, l’affichage des messages réels et le rendu des textes non fiables.
- Page locale servie avec HTTP 200 et nouvelle vue intégrée.
- Aucune nouvelle campagne Llama ou Docker exécutée pour cette modification d’affichage.
- Ces contrôles ne constituent pas une inspection visuelle dans un navigateur réel ni une validation statistique des agents.

Les rapports historiques et les décisions déjà enregistrées conservent leur portée initiale. Une simulation JSON réussie reste distincte d’un essai Docker ; une concordance Llama reste distincte d’une validation métier.
