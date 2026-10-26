# Profil 2.03 — voie d’entraînement sans annotation manuelle

État au 10 octobre 2026. Pour répondre à la demande d’éviter une revue manuelle dossier par dossier, une expérience séparée utilise un signal faible : le chevauchement entre un fichier candidat et les fichiers touchés par le correctif Defects4J. Cette relation ne démontre pas la cause de l’échec. L’adaptateur est exploratoire et ne sera pas déclaré expert.

## Corpus construit

Le convertisseur `prepare_localization_weak_corpus.py` a produit `datasets/localization-weak-patch-v3` sans modifier les files de revue humaines ni les anciens résultats. Il conserve les partitions par dépôt : 38 exemples train venant de neuf projets et 8 exemples validation provenant de Chart, JxPath et Mockito. Aucun dépôt ne traverse les partitions. Les licences et notices présentes dans les projets sélectionnés ont été copiées dans `licenses/` avec vérification SHA256.

Une ligne n’est retenue que si exactement un fichier distinct parmi les candidats croise la référence du patch. Les cas sans correspondance ne sont pas transformés en exemples d’abstention, car l’absence de chevauchement n’est pas une preuve négative. Les cas à plusieurs fichiers modifiés parmi les candidats sont écartés, car le patch n’offre pas d’ordre de pertinence. JacksonCore-1, Lang-8 et Math-2 restent exclus comme reproductions ambiguës.

Les prompts ne contiennent aucune référence de patch. Chaque cible conserve `confidence: null` et `authorizes_execution: false`. Les métadonnées déclarent `weak_patch_file_overlap`, `human_reviewed: false`, `training_approved: false`, `causal_validated: false` et `expert_validated: false`. Le validateur refuse les fuites de référence, les projets communs entre splits et toute revendication d’expertise.

Les projets train ont des termes Apache détectés. La validation inclut aussi Chart (LGPL/GPL) et Mockito (Apache/BSD/MIT) pour conserver 8 cas, avec les fichiers de licence/notice trouvés attachés au corpus. Le scan des termes et la conservation des notices ne constituent pas une validation juridique.

## Exécution QLoRA

Le trainer historique de données approuvées reste strict. L’option explicite `--weak-patch` active un régime distinct qui n’enregistre aucune approbation humaine. Paramètres de départ : Qwen3-4B-Instruct-2507 figé à la révision `cdbee75f17c01a7cc42f958dc650907174af0554`, QLoRA NF4, rang 8, alpha 16, 2 époques, longueur maximale 2048 et graine 42.

Le notebook privé auto-contenu est `kaggle-localization-weak-patch-v2/training.ipynb` : [Kaggle](https://www.kaggle.com/code/chamsdl/idp-qwen3-localization-weak-patch-v1). La version 1 du kernel a échoué avant l’entraînement à cause d’une indentation invalide dans la cellule smoke, repérée par compilation locale. La version 2 a terminé sur une Tesla T4. Son smoke test de deux étapes a enregistré deux gradients finis non nuls et sauvegardé un adaptateur. L’entraînement complet a exécuté deux époques : durée 449,9 s, perte d’entraînement 1,316 et perte de validation 1,046. L’adaptateur et les rapports récupérés sont regroupés dans `results/localization-weak-patch-v1-completed-v2/`.

Sur les 8 exemples de validation répartis entre Chart, JxPath et Mockito, Qwen de base a obtenu 4/8 réponses conformes au schéma et 4/8 fichiers de patch au premier rang (MRR 0,50). L’adaptateur a obtenu 3/8 conformes et 3/8 au premier rang (MRR 0,375). Les 8 réponses étaient du JSON analysable, mais les réponses non conformes des deux modèles omettaient `evidence_ids`; le modèle de base avait 4 erreurs de ce type, l’adaptateur 5. Pour les trois cas dont le schéma était valide chez les deux modèles (Chart-6, JxPath-5 et Mockito-7), les fichiers produits étaient identiques. Chart-4 est le seul cas où l’adaptateur a dégradé le respect du schéma. Il n’a corrigé aucun des cinq cas non conformes de Qwen de base. L’adaptateur n’améliore donc pas cette validation et ne doit pas remplacer la base pour l’instant.

Ces proportions sont très incertaines avec huit cas, et la cible demeure le chevauchement du patch, non une cause vérifiée ni une revue sémantique. Il n’y a pas de validation d’expertise. Les générations, métriques, manifests, gradients et adaptateur sont conservés dans `results/localization-weak-patch-v1-completed-v2/`.

## Contrôles locaux

- `python -m training_kaggle.train_localization_qlora --data training_kaggle/datasets/localization-weak-patch-v3 --out <nouveau-chemin> --inspect-only --weak-patch` : 38 train / 8 validation.
- `python -m unittest training_kaggle.test_localization_weak_corpus -v` : 3 contrôles réussis, dont le refus d’une fuite de référence et d’une fausse déclaration d’expertise.
- Toutes les cellules du notebook généré compilent localement.
- Smoke test et entraînement QLoRA exécutés sur Kaggle; métriques et adaptateur téléchargés puis empreintés.

La voie « human-reviewed » reste disponible séparément ; aucune revue, signature ou approbation humaine n’a été simulée.
