# Validation de la consigne de localisation v2

Le statut d'exemple est désormais `candidate`. La consigne décrit séparément
les deux valeurs autorisées et interdit de recopier une description d'énumération.
Le validateur reste inchangé. Aucun résultat historique n'est normalisé ou effacé.

Partition validation : Chart, JxPath, Mockito, allocation historique conservée.
24 cas prévus, 18 reproduits, 4 timeouts, 1 non reproduit, 1 en attente lors
de l'export. Entrées et références séparées et figées par SHA256 dans
`datasets/defects4j-validation-evidence-v1`.

Notebook distinct :
https://www.kaggle.com/code/chamsdl/idp-qwen3-validation-prompt-v2

Comparaison base/synthétique/RCAEval, inférence uniquement. Calcul d'attention
par blocs conservé. Licences et sources des extraits embarquées, y compris
`licence-LGPL.txt` pour Chart. Aucune approbation humaine créée.

Compilation des cellules, extraction complète du bundle, contrôle préalable
et absence d'entrées test ont été vérifiés localement. Les résultats GPU
restent à récupérer après la fin du notebook. Les résultats du test précédent
demeurent dans `comparison-v6-results` et son notebook n'est pas resoumis.

Première exécution arrêtée avant génération : Chart-4 dépasse la limite de
12000 tokens. Mesure locale avec le tokenizer sauvegardé : Chart-4 31561,
Mockito-2 14289, autres entrées au maximum 7156. Deuxième soumission :
limite 32768 identique pour les trois expériences, aucune troncature,
`logits_to_keep=1` pour éviter de calculer la projection vocabulaire de
tous les tokens du prompt. Attention par blocs conservée. La consigne
v2, les données et les hashes restent inchangés. Compilation du notebook
réussie ; performance et mémoire sur GPU restent à vérifier.
