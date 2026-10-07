# Vérification et corrections des 31 idées — 7 octobre 2026

Les 31 idées ont été testées successivement via l'API authentifiée avec Ollama local. Les résultats et le [rapport par idée](../lab/results/all-ideas-20261007/REPORT.md) sont conservés séparément des anciennes campagnes. La [matrice CSV](../lab/results/all-ideas-20261007/MATRICE_31.csv) indique la méthode, le résultat, les corrections, la provenance de la trace et le rôle réel de Llama.

## Résultats exécutés

- 31 réponses Ollama réelles dans `initial02/`, une par idée, sur les JSON préchargés du parcours historique.
- 19 reprises réelles dans `corrected01/`, puis deux nouvelles reprises de 2.02 et 2.04 dans `corrected02/` : **52 réponses réelles** au total. Les erreurs intermédiaires sont conservées.
- Les dernières réponses des 31 idées ont un format et une référence valides, sans erreur des contrôles ciblés. Leur texte a été inspecté par l'assistant ; une validation humaine indépendante reste requise.
- **231/231 cas fonctionnels des outils** ont été réexécutés sur des données synthétiques : nominal, adverse, absent, inconnu, invalide, futur, injection et frontières applicables. Ces cas ne sont pas 231 appels Llama.
- **101/101 variantes de contrats corrigés** passent les contrôles de schéma et de domaines, sans nouvel appel Llama.
- **38 tests logiciels** et **9 contrôles DOM simulés** passent. Aucun test de rendu dans un navigateur réel n'est revendiqué.
- Les **31 profils actifs et installés correspondent aux profils réellement testés**. Les 38 fichiers scellés historiques et les cinq fichiers figés de l'ancienne comparaison restent inchangés.

Les preuves détaillées sont [verification-final.json](../lab/results/all-ideas-20261007/verification-final.json), [functional01/results.json](../lab/results/all-ideas-20261007/functional01/results.json), [revision-contracts-final.json](../lab/results/all-ideas-20261007/revision-contracts-final.json) et [preservation.json](../lab/results/all-ideas-20261007/preservation.json). Le lancement `initial01/` a rencontré une API arrêtée et n'a exécuté aucun appel Llama ; il n'est pas compté dans les 52 réponses.

## Corrections

Les 19 idées ajustées sont 1.04, 1.07, 1.08, 1.09, 2.02, 2.03, 2.04, 2.06, 2.07, 2.08, 3.02, 3.05, 3.12, 4.02, 4.03, 4.04, 4.05, 4.09 et 4.10.

Les corrections traitent notamment les résultats disponibles déclarés absents, les valeurs de preuve traduites ou remplacées par des booléens, les actions rejetées comptées comme admissibles, l'exposition réseau confondue avec l'absence d'authentification, les preuves inconnues confondues avec des échecs, et la déduplication des alertes ignorée. Les prochains contrôles de reproduction, localisation, approbation et simulation sont recentrés sur le travail pertinent à l'idée.

Pour 2.02, le contexte retient la fin du long message observé et ses dates. Un dossier disponible ne confirme pas la cause ; `confirmed_cause=null` ne rend pas ce dossier absent. Pour 1.08, la procédure originale est affichée dans l'interface sans traduction de la preuve source. Pour 3.02, le score est décrit comme une sortie non calibrée de la classe cible, sans annoncer un défaut découvert.

## Rôle réel de Llama après correction

Le nombre de profils reste 31, avec des poids Llama partagés et aucun fine-tuning. Les graphes, règles, comparaisons, recherches et prévisions conservent leurs outils spécialisés.

Sur les dernières traces, **17 décisions sont explicitement déterminées par les outils**, **15 explications utilisent une formulation contrôlée avant inférence**, et **17 prochains contrôles sont des procédures de revue fixées par idée**. Ces catégories se recouvrent. L'interface affiche ces modes ; les traces portent `decision_owner`, `decision_forced_to_specialist`, `explanation_mode` et `next_check_mode` selon le cas.

Cela fiabilise la présentation des résultats calculés ; cela **ne démontre pas une amélioration de la prédiction indépendante de Llama**. Une sortie contrainte reste un appel Ollama réel, mais sa concordance imposée ne mesure pas l'intelligence ou la précision autonome du modèle. Aucun texte erroné n'est remplacé après réception pour simuler une réussite.

Les idées corrigées utilisent `profiles-v2.5-idea-review`. 2.01 conserve `profiles-v2.4-action-risk`, les capacités numériques non modifiées restent en 2.1, et les autres profils restent en 2. Les empreintes de profil correspondent aux traces vérifiées, même lorsque plusieurs configurations partagent un badge de version.

## Limites et présentation

3.03 conserve `needs_data` car le parcours ne fournit ni scan réel ni politique. 3.06 conserve `needs_data` faute de lignes modifiées admissibles. Ces abstentions sont attendues ; elles ne prouvent pas que les scanners ou la collecte CI sont intégrés. Les scores supervisés sont de laboratoire et non calibrés. Les sources réelles du parcours sont historiques ; elles ne constituent pas une nouvelle collecte Docker ou CI externe.

Les fixtures et leurs variantes appartiennent à des familles déjà utilisées en développement. Les reprises après correction ne sont pas un test final indépendant. Aucune précision métier, calibration opérationnelle, réduction de MTTR ou validation de production n'est revendiquée. Aucun acte de remédiation, message externe ou modification de production n'est exécuté.

Actualiser [localhost:8005](http://localhost:8005) avec **Ctrl+F5**, choisir une idée et lancer un nouveau test. Les anciennes cartes restent des traces historiques. Le rapport fournit les commandes pour rejouer les tests dans de nouveaux dossiers, sans afficher les jetons.
