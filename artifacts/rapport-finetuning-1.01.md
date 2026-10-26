# Rapport de clôture du point actuel — 1.01 — 13 octobre 2026

[FAIT] Statut : **prototype exploratoire**. Aucun résultat ne pourra être qualifié de « démontré ». Ce rapport ne prétend pas qu'un fine-tuning ou son évaluation finale ont eu lieu.

## Données et limites

[FAIT] LogChunks 1.0.0, DOI 10.5281/zenodo.3632351, archive Dataset déclarée **CC BY 4.0**. Tâche : extraction du passage décisif uniquement, aucune famille entraînée, aucun label LLM. 797 annotations d'origine ; exclusions : 270 non alignées, 21 multiples, 310 sans SHA explicite univoque, 39 commits non confirmés par le contrôle utilisé, 3 passages au-delà du budget en caractères, 1 quasi-doublon. Corpus figé : **112 train / 20 val / 21 test**, partitions par projet, seed 42, manifest SHA256 dans data/1_01.

[FAIT] Biais de position conservé : **69/153 passages dans le dernier dixième**. Logs tronqués lors de construction à 12 000 caractères ; aucune nouvelle troncature pendant validation. Le budget de contexte commun laisse 18/20 val admissibles, les deux autres comptent zéro. Pour le SFT à citation JSON exacte, il reste **63 train admissibles**, sous le seuil d'arrêt de 100 ; aucune baisse de seuil autorisée automatiquement.

[FAIT] Les scripts de baseline et de génération ouvrent uniquement train/val. Le test de 21 reste fermé. La comparaison finale unique n'est pas consommée.

## Résultats de validation exécutés

| Condition | F1 caractères val | IC 95 % bootstrap par projet | Couverture de réponse acceptée |
| --- | ---: | --- | ---: |
| TF-IDF-lignes + régression logistique | 0,507 | [0,157 ; 0,727] | Baseline toujours définie |
| Llama 3.1 8B Q4_K_M | 0,034 | [0,000 ; 0,072] | 3/20 = 15 % |
| Qwen3-4B-Instruct-2507 Q4_K_M | 0,000 | [0,000 ; 0,000] | 0/20 = 0 % |

[FAIT] TF-IDF : F1 validation croisée par projet 0,250, cinq plis train+val ; baseline de dernières lignes 0,145 en CV, première ligne d'erreur 0,096. Les règles actuelles 1.01 ne produisent pas de span et ne sont pas transformées en extracteur inventé. Le N de queue choisi sur val est 30 ; son estimation val est optimiste, les plis extérieurs emploient une sélection interne par projet.

[FAIT] Llama : JSON valide final 18/20, 11 abstentions, 3 réponses acceptées, 4 rejets, 2 non-évaluables. Les 8 erreurs de transport initiales ont été traitées par une unique correction, num_ctx=5927, keep_alive=30m, timeout 600s, un retry de transport maximum, requêtes séquentielles. Aucune erreur de transport n'a persisté dans les huit corrections ; la règle « non fiable sur le PC cible » pour échecs techniques persistants n'est donc pas déclenchée. Cela ne valide pas sa qualité d'extraction.

[FAIT] Qwen : JSON valide final 17/20 = **85 %**, 17 rejets, 1 erreur de transport, 2 non-évaluables. La syntaxe JSON ne garantit ni les références ni le respect du mode de sortie. Citations finales présentes littéralement : Llama 3/4 citations non vides, Qwen 8/17 ; un texte présent peut néanmoins être rejeté pour mode de sortie incohérent. Les réponses invalides ne sont pas réparées.

[FAIT] Latence finale par cas effectivement tenté, incluant retries autorisés : Llama médiane **23,8 s**, P90 **133,9 s** ; Qwen médiane **58,7 s**, P90 **90,0 s**. Les anciennes tentatives Llama restent conservées ; ces latences ne gomment pas leur coût. GPU mesuré RTX 3050 Laptop 4 Go. Chargements observés Ollama : Llama environ 6,15 Go total/2,23 Go VRAM, Qwen 3,82 Go total/2,29 Go VRAM ; pas de mesure de pic. Les estimations mémoire et les durées détaillées figurent dans le rapport étape 4.

## Décision appliquée

[FAIT] **Cas 2** de la règle utilisateur : les bases restent sous TF-IDF et sous 70 % de couverture, et Qwen atteint au moins 80 % de JSON valide. **Préparation d'un fine-tuning Qwen à titre exploratoire**, sans affirmation de gain futur. Aucun modèle ni baseline n'est activé automatiquement dans l'application.

[INTERPRÉTATION] Une marge sous le plafond d'annotation existe, mais les scores actuels reflètent aussi des défauts de contrat, des abstentions excessives et des limites de contexte. Ils ne prouvent pas qu'un entraînement sur le petit volume restant améliorera l'extraction.

[FAIT] Un notebook Kaggle est préparé, single T4, NF4/float16, TRL+PEFT et versions épinglées, révision Qwen `cdbee75f17c01a7cc42f958dc650907174af0554`, prompt masqué dans la perte, smoke 30 steps, base neuve pour le run complet, early stopping sur val, trois epochs maximum, adapter/loss/validation/hashes sauvegardés. **Il s'arrête avant installation et entraînement**, car 63 train sont sous 100. Le blocage doit être résolu explicitement ; aucun budget ni seuil relevé par l'agent.

## Phase annoncée « run Kaggle terminé » : non vérifiable

[FAIT] Aucun dossier d'adaptateur 1.01 identifié dans artifacts/ ou les résultats inspectés. Le chemin fourni est littéralement `artifacts/<dossier>` ; après clarification, l'utilisateur n'en connaît pas le chemin. Les adaptateurs des autres profils et l'ancien multitâche synthétique ne sont pas substitués.

[INCONNU] Hash du dataset consommé, seed, versions, révision chargée, train/val loss et sur-apprentissage du run annoncé : aucune conclusion possible sans ses journaux. L'évaluation base/adaptateur/TF-IDF/position sur test n'a pas eu lieu. Aucun verdict d'adaptateur (« avantage observé », « aucun avantage démontré », « dégradé ») n'est attribué en l'absence d'évaluation.

[FAIT] Les 10 logs hors distribution, la revue des cas test, la fusion et conversion d'adaptateur, sa réévaluation GGUF et l'intégration ne sont pas exécutés. Aucun diff d'intégration appliqué ; il ne serait pas justifié de choisir un modèle servi sur un verdict inexistant. Les futurs fichiers existants ne seront modifiés qu'après présentation et accord sur le diff minimal. Aucune exécution déclenchée.

## Vérifications restant nécessaires

[FAIT] Avant de lancer le notebook : décision explicite sur les 63 train utilisables, sans reconstruire ni modifier silencieusement le corpus ou le protocole ; puis contrôles de budget, masquage de perte et smoke sur T4. Si un vrai run 1.01 existe déjà, fournir son dossier identifiable et ses journaux avant toute consommation du test. Le README du paquet décrit l'upload train/val uniquement, les commandes d'installation et les fichiers à rapatrier.

[INTERPRÉTATION] Limites conservées : seulement 112 train d'origine, 63 admissibles au budget prévu, test de 21 cas/8 projets, contamination possible de LogChunks, corrélation intra-projet, annotations imparfaites, fenêtres guidées par la cible lors de curation, biais de position et changement de backend/quantification. Aucun résultat local Q4_K_M transféré automatiquement à HF NF4 ou à un adaptateur fusionné.

[FAIT] **1.04 arrêté : « aucune source admissible (licence ou cible manquante) ».** Brouillons de demandes IDoFT/FlakyCat préparés sans envoi. L'anomalie SHA256 de l'ancien corpus synthétique est conservée comme limite de traçabilité ; aucune ligne de ce corpus réutilisée.

## Livrables et reproduction

[FAIT] Rapport détaillé : `artifacts/finetuning-101-exploratory-step3-4-20261013/finish-validation/rapport-etape4.md`. Décision : `finish-validation/decision.json`. Comparaisons appariées par projet : `finish-validation/paired-val-bootstrap.json`. Toutes les requêtes, sorties et corrections sont conservées séparément. Notebook et paquet : `kaggle-profile101-exploratory/`, avec SHA256. Manifeste de clôture : `finish-validation/manifest.json`.

```powershell
python -m unittest discover -s tests_extraction101 -v
python -m training_kaggle.evaluate_extraction101_baselines --data data/1_01 --out artifacts/extraction101-baselines-reproduction
```

[FAIT] Ne pas régénérer les sorties ni ouvrir le test pour reproduire les métriques de validation. Sept tests passent ; syntaxe du notebook et du driver vérifiée. Kaggle, smoke et training non exécutés. Point d'arrêt réel : volume utilisable et artefacts annoncés manquants.

## Decision utilisateur finale du 13 octobre 2026

[FAIT] Seuil de 100 conserve ; fine-tuning 1.01 arrete par l'utilisateur apres le compte de 63 train admissibles. Le cas 2 de la regle de validation reste consigne et n'est pas reetiquete cas 3. Notebook prepare mais abandonne : ne pas lancer. Aucun entrainement, aucun adaptateur, test ferme.

[INTERPRETATION] Solution proposee : TF-IDF-lignes + validation et repli, prototype exploratoire. Plan d'integration et diff minimal dans finish-validation/plan-integration-non-applique.md ; aucune edition backend/front appliquee.
