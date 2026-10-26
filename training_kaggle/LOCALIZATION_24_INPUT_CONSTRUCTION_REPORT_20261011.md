# Rapport de construction des 24 entrees - 11 octobre 2026

[FAIT] Option B signifie une campagne d evaluation unique sur ces 24 cas ; il n existe pas de campagne de confirmation distincte prevue.

[FAIT] Le kernel Kaggle v7 a produit 24 lignes : Compress 8, Jsoup 8, Time 8. Les 24 pools ne contiennent que des fichiers source Java sous `src/main/java`; 23 cas ont 7 candidats et Jsoup-91 en a 3. Aucun patch ou fichier de reference n a ete ouvert, et BM25 n a pas ete utilise.

[FAIT] Le nombre de prompts <= 4096 tokens est 0/24. Les 24 cas sont marques `non_evaluable_prompt_too_long`; aucune troncature n a ete faite. Le seuil minimal de 12 cas evaluables n est donc pas atteint pour cette configuration. La presence des cibles dans les pools reste inconnue, puisque les references demeurent fermees.

[FAIT] Aucune generation ni evaluation de modele n a ete lancee. Le manifeste confirme `model_weights_loaded=false`, `model_evaluation_performed=false`, `references_opened=false`, `patches_opened=false` et `bm25_used=false`. L audit structurel liant la cible aux chemins, noms et longueurs d extraits est reporte : il doit suivre le gel des sorties du modele, avec les references ouvertes ensuite, avant tout scoring.

[FAIT] Limites : contamination de Defects4J dans le pre-entrainement de Qwen possible ; pool majoritairement issu du meme paquet, donc tache potentiellement plus facile et moins proche d un incident CI reel ; BM25 ne serait pas une baseline independante s il etait calcule ensuite sur le pool partage. La correlation intra-projet rendrait un bootstrap par cas optimiste.

[FAIT] Les donnees gelees sont dans `training_kaggle/results/localization-24-input-builder-attempt7/` : `inputs.jsonl`, `manifest.json`, `process_result.json` et `localization-24-inputs-v1.zip`.

## Comptes et longueurs par cas

| Projet / cas | Fichiers source candidats distincts | Longueur du prompt B (tokens) | Etat longueur |
|---|---:|---:|---|
| [FAIT] Compress-22 | 7 | 5406 | non_evaluable_prompt_too_long |
| [FAIT] Compress-25 | 7 | 5187 | non_evaluable_prompt_too_long |
| [FAIT] Compress-16 | 7 | 5096 | non_evaluable_prompt_too_long |
| [FAIT] Compress-15 | 7 | 5136 | non_evaluable_prompt_too_long |
| [FAIT] Compress-19 | 7 | 5198 | non_evaluable_prompt_too_long |
| [FAIT] Compress-13 | 7 | 5991 | non_evaluable_prompt_too_long |
| [FAIT] Compress-10 | 7 | 5054 | non_evaluable_prompt_too_long |
| [FAIT] Compress-37 | 7 | 5172 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-91 | 3 | 4722 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-85 | 7 | 4540 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-84 | 7 | 5125 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-53 | 7 | 4762 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-43 | 7 | 5931 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-46 | 7 | 4735 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-67 | 7 | 4905 | non_evaluable_prompt_too_long |
| [FAIT] Jsoup-17 | 7 | 5122 | non_evaluable_prompt_too_long |
| [FAIT] Time-22 | 7 | 5701 | non_evaluable_prompt_too_long |
| [FAIT] Time-23 | 7 | 4855 | non_evaluable_prompt_too_long |
| [FAIT] Time-27 | 7 | 4906 | non_evaluable_prompt_too_long |
| [FAIT] Time-15 | 7 | 5028 | non_evaluable_prompt_too_long |
| [FAIT] Time-16 | 7 | 10260 | non_evaluable_prompt_too_long |
| [FAIT] Time-25 | 7 | 6816 | non_evaluable_prompt_too_long |
| [FAIT] Time-19 | 7 | 4881 | non_evaluable_prompt_too_long |
| [FAIT] Time-24 | 7 | 10108 | non_evaluable_prompt_too_long |

[FAIT] Totaux : Compress 8/8, Jsoup 8/8, Time 8/8 ; candidats source : Compress 56, Jsoup 52, Time 56 (164 au total) ; prompts <= 4096 : 0/24. Ces comptes ne disent rien sur la presence des cibles dans les pools.

## Empreintes SHA256

- [FAIT] Protocole initial: `c77178c3d38a36c11fee0d4250d2068c36db2d8bc27fd50eb7d474efbbc285ac` (`training_kaggle/LOCALIZATION_24_INPUT_CONSTRUCTION_PROTOCOL_20261010.md`)
- [FAIT] Addendum numero 2 gele: `523917d044b23eda0353014e7f5fa0e9b9c43945ca5051dbeaab172f765f50d6` (`training_kaggle/LOCALIZATION_24_INPUT_CONSTRUCTION_PROTOCOL_ADDENDUM_2_20261010.md`)
- [FAIT] File des 24 cas: `349e8d9d1758b6c27a3ca1bd25baa5dfeb0a0c1eb6d469ba53eaa4dc19bd1a78` (`training_kaggle/datasets/defects4j-new-holdout-reproduction-v1/reproduction_queue.jsonl`)
- [FAIT] Audit des racines source: `0f91cc0b607100fa7c72545a055ed0f7bf6d3f8b5f90aba5440a7985d31d937b` (`training_kaggle/LOCALIZATION_24_SOURCE_ROOTS_AUDIT_20261010.json`)
- [FAIT] Entrees gelees: `1e13f22d4e66ed65a5d811b156144f8483ba5bc4622ff098dad31560ec8f2147` (`training_kaggle/results/localization-24-input-builder-attempt7/inputs.jsonl`)
- [FAIT] Manifeste: `fde18e4686778b1e2ef3616bda1744025314b30f3047ccb6495d915d9fef7162` (`training_kaggle/results/localization-24-input-builder-attempt7/manifest.json`)
- [FAIT] Archive: `8a249cab47e60d8cee70b556496c6ae88f7f16c9dee4ec4604992c75d1d06283` (`training_kaggle/results/localization-24-input-builder-attempt7/localization-24-inputs-v1.zip`)
- [FAIT] Resultat du job: `fb1457417b38a97d2bf059fb580fbded0bccf5f85693ddcb07641591f17fb93d` (`training_kaggle/results/localization-24-input-builder-attempt7/process_result.json`)
- [FAIT] Constructeur: `387b72143da044b96d3bf48c3762f70a9904e194127e7de93f1be53ac127f02f` (`training_kaggle/construct_localization_24_inputs.py`)
- [FAIT] Notebook Kaggle: `61ad2fcf5b27ab26464bd82ab632316369ad89f5593d7b0233dc70f1f617dee2` (`training_kaggle/kaggle-localization-24-input-builder-v1/input-build.ipynb`)

- [FAIT] Consigne B integree au constructeur: `119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8`

## Historique technique

[FAIT] La version 6 a echoue apres les 24 checkouts parce que la mesure de longueur accedait a `.shape` au lieu de `BatchEncoding["input_ids"].shape`. La version 7 a corrige uniquement cet acces. Le gabarit, la revision de tokenizer, le pool, la regle de selection, le melange, les budgets et les seuils sont restes identiques. Les sorties de la version 6 sont conservees dans `training_kaggle/results/localization-24-input-builder-attempt6/`.

[FAIT] La preparation s arrete ici : aucune reference n est ouverte et aucune evaluation de modele n est lancee. [INCONNU] Le chevauchement des cibles faibles avec les pools n est pas mesure.
