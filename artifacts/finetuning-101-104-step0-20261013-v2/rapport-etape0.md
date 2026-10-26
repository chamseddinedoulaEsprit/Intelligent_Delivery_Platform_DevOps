# Étape 0 — État existant de 1.01 et 1.04

[FAIT] Audit local uniquement. Aucun dataset public téléchargé ou évalué, aucun appel réseau ou LLM, aucun entraînement, aucune installation, aucun fichier existant modifié. Les scripts des anciens diagnostics n'ont pas été relancés. Le fichier evidence.json contient les sources, empreintes et comptes réellement effectués.

| Dimension | 1.01 | 1.04 |
| --- | --- | --- |
| Profil configuré | Llama 3.1 8B, consigne spécialisée | Llama 3.1 8B, consigne spécialisée |
| Calcul actuel | Signatures regex ; unknown si aucune ou plusieurs familles | Pass/fail mixtes à test, commit, environnement, artefact, seed et ordre identiques |
| Adaptateur dédié pour la nouvelle tâche | Non identifié dans les chemins inventoriés | Non identifié dans les chemins inventoriés |
| Adaptateur historique commun | Qwen3 multitâche, distillation synthétique | Le même adaptateur commun |
| Diagnostics archivés | Présents, exemples fictifs | Présents, exemples fictifs |
| Évaluation publique indépendante de la nouvelle tâche | Non identifiée | Non identifiée |
| Intégration existante | Calcul spécialisé + profil Llama consultatif | Calcul spécialisé + profil Llama consultatif |

## Profils réellement résolus par le code

[FAIT] 1.01 : alias `idp-review-1-01:aaee0126c99c`, base `llama3.1:8b`, version `profiles-v2`. Le code annonce une personnalisation par consigne sans fine-tuning Llama. Aucun contrôle du processus serveur actuellement chargé ni des tags installés n'a été effectué dans cet audit.

[FAIT] 1.04 : alias `idp-review-1-04:410983df4c17`, base `llama3.1:8b`, version `profiles-v2.5-idea-review`. Le code annonce une personnalisation par consigne sans fine-tuning Llama. Aucun contrôle du processus serveur actuellement chargé ni des tags installés n'a été effectué dans cet audit.

## Adaptateur et diagnostics historiques

[FAIT] `idp-multitask-20261008-195130/adapter/adapter_model.safetensors` est présent. Son manifeste décrit Qwen/Qwen3-4B-Instruct-2507, révision demandée et résolue cdbee75f17c01a7cc42f958dc650907174af0554, un T4, deux époques, tool_distillation=true, expert_validated=false. Ce sont des artefacts historiques inspectés, pas un entraînement réexécuté ici.

[FAIT] Corpus historique train, lignes comptées : 384 au total ; 1.01 : 24 ; 1.04 : 24. Lignes synthetic=true : 384. Correspondance SHA256 avec le manifeste d'entraînement : False.

[FAIT] Corpus historique validation, lignes comptées : 64 au total ; 1.01 : 4 ; 1.04 : 4. Lignes synthetic=true : 64. Correspondance SHA256 avec le manifeste d'entraînement : False.

[FAIT] Corpus historique test, lignes comptées : 64 au total ; 1.01 : 4 ; 1.04 : 4. Lignes synthetic=true : 64. Correspondance SHA256 avec le manifeste d'entraînement : False.

[FAIT] Anomalie de traçabilité : les trois fichiers de corpus actuels ont des SHA256 différents des empreintes du manifeste historique. Les comptes ci-dessus décrivent les fichiers actuels uniquement ; leur identité avec les données réellement utilisées pour entraîner cet adaptateur n'est pas établie. Les empreintes attendues et observées figurent dans evidence.json. Aucun fichier historique n'a été corrigé.

[INCONNU] La cause de cette différence et le nombre exact d'exemples par profil effectivement consommés par l'entraînement historique ne sont pas établis par cet audit.

[FAIT] Le fichier test_metrics.json historique déclare 4/4 JSON valides, décisions et références exactes pour chacune des deux idées. Ces scores déclarés ne sont pas recalculés ; le manifeste décrit une distillation synthétique et ces scores ne prouvent pas la généralisation aux tâches demandées. Les documents historiques signalent des gabarits apparentés entre partitions. Ce corpus est exclu du futur corpus public fiable.

[FAIT] Le fichier paired-all.json contient deux sorties archivées par idée, sur un cas nominal fictif et deux versions de profil. Pour 1.01, une sortie est protocol_valid et l'autre semantic_issue ; pour 1.04, protocol_valid et review_required. Cela illustre notamment qu'un accord avec l'outil ne suffit pas à valider l'explication.

[FAIT] Une campagne de quinze pilotes synthétiques a été préparée. Le statut Kaggle archivé du 12 octobre indique ERROR pour ce kernel. Les registres de campagne publique marquent 1.01 et 1.04 blocked, training_executed=false, corpus non admis. Une préparation ou soumission n'est pas comptée comme un adaptateur dédié entraîné avec succès.

[INCONNU] L'existence d'autres adaptateurs ou évaluations hors des chemins locaux inspectés n'est pas établie. La validité sémantique des diagnostics archivés n'a pas été revue humainement pendant cette étape.

## Client LLM et contrat actuel

[FAIT] `model_workflow/server.py` appelle `model_workflow.review_v21.propose` en mode personnalisé après le calcul spécialisé. Cette fonction utilise `lab.llm.OllamaClient`, un transport requests vers http://127.0.0.1:11434 par défaut, proxies d'environnement désactivés, délai configurable, streaming désactivé et format JSON contraint par schéma. Paramètres usuels : temperature=0, seed=42, num_ctx=4096, num_predict=320. Les alias des profils sélectionnent actuellement Llama, pas les futurs adaptateurs Qwen 1.01/1.04.

[FAIT] Le contrat historique comporte decision, evidence_id, reason, next_check et claims. La réponse subit une validation JSON/schema puis les contrôles de revue. Il ne contient ni decisive_excerpt_span ni flaky_category.

[FAIT] `explainer_core.llm_client.LLMClient` et FakeLLMClient existent. `explainer_core.app_client.AppLLMClient` réutilise le transport Ollama, mais accepte actuellement seulement 3.06 et 4.09. Il n'est donc pas un branchement déjà prêt pour 1.01/1.04. Toute adaptation future devra être proposée par diff et validée.

## Écart avec les objectifs autorisés

[INTERPRÉTATION] 1.01 nécessite une tâche d'extraction sourcée, avec famille seulement si des labels indépendants existent. Les signatures internes ne sont ni des annotations humaines ni un benchmark de spans.

[INTERPRÉTATION] 1.04 doit distinguer constat d'instabilité et classification des causes de flakiness. Les décisions suspected_flaky / insufficient_controls / no_mixed_outcomes ne sont pas des catégories de cause. Aucune substitution de labels n'est justifiée.

[INCONNU] Les licences des données, labels réellement disponibles et volumes exploitables des corpus demandés n'ont pas encore été vérifiés. Le seuil de 200 train par profil n'est pas établi. Ces vérifications appartiennent à l'étape 1.

[INTERPRÉTATION] À clarifier avant l'évaluation : les étapes 3/4 évoquent le test avant l'étape 7 « une fois ». Pour conserver une comparaison indépendante, les choix intermédiaires devraient s'appuyer uniquement sur val, puis les trois conditions figées être comparées sur test dans une campagne finale unique. Aucune règle n'est modifiée à cette étape.

## Reproduction et point d'arrêt

```powershell
python -m training_kaggle.audit_profiles_101_104_step0 --out artifacts/finetuning-101-104-step0-reproduction
```

[FAIT] Le dossier de sortie doit être nouveau ; aucun écrasement. Python et les dépendances déjà présentes de l'application ont été utilisés. Aucune commande d'installation n'a été exécutée.

[FAIT] Fichiers créés : ce rapport, evidence.json, manifest.json, et le script d'audit additif. Arrêt après l'étape 0. L'étape 1 attend la validation utilisateur. Statut des deux futurs modèles : prototype.
