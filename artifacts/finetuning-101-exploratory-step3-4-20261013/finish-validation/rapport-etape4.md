# Rapport étape 4 — 1.01 — 13 octobre 2026

[FAIT] Statut **prototype exploratoire** ; aucun résultat ne pourra être qualifié de démontré. Corpus LogChunks CC BY 4.0, 112 train / 20 val / 21 test. Biais de position : 69/153 passages dans le dernier dixième. 1.04 arrêté, aucune source admissible (licence ou cible manquante). Test fermé ; aucun entraînement ou installation.

[FAIT] Le protocole et la règle utilisateur sont gelés avant la fin de validation. Les deux modèles utilisent les mêmes 20 cas et métriques ; abstentions, rejets, transport et dépassements de contexte valent zéro. Tous les ratios principaux ont pour dénominateur 20 ; les ratios sur tentatives sont aussi fournis. Il ne faut pas confondre JSON valide et sortie acceptée.

| Modèle | JSON premier/final | Références finales | Couverture | Abstention | F1 caractères [IC 95 % projet] | Latence médiane/P90 |
| --- | --- | --- | --- | --- | --- | --- |
| llama | 18/20 ; 18/20 | 14/20 | 15% | 55% | 0.034 [0.000, 0.072] | 23.8/133.9 s |
| qwen | 17/20 ; 17/20 | 0/20 | 0% | 0% | 0.000 [0.000, 0.000] | 58.7/90.0 s |

[FAIT] TF-IDF-lignes : F1 val 0.507 [0.157, 0.727] ; validation croisée par projet 0.250. Bootstrap par projet 10 000 tirages, 6 projets val, IC descriptifs exploratoires. Les 20 IDs sont les mêmes ; les modèles n'utilisent que 18 entrées admissibles en commun et les 2 autres comptent zéro. Aucun nouveau découpage ni réglage test.

[FAIT] llama, statuts : {"model_abstained": 11, "candidate_accepted": 3, "non_evaluable": 2, "rejected_by_guard": 4}. JSON final sur tentatives : 18/18.

[FAIT] qwen, statuts : {"rejected_by_guard": 17, "non_evaluable": 2, "transport_error": 1}. JSON final sur tentatives : 17/18.

[FAIT] llama : citations non vides finales 4, dont 3 présentes littéralement dans le log. Ce contrôle textuel est distinct du garde-fou : une citation présente peut accompagner un mode de sortie interdit et donc un rejet.

[FAIT] qwen : citations non vides finales 17, dont 8 présentes littéralement dans le log. Ce contrôle textuel est distinct du garde-fou : une citation présente peut accompagner un mode de sortie interdit et donc un rejet.

[FAIT] Correction Llama unique : num_ctx=5927, keep_alive=30m, timeout=600s, requêtes séquentielles, un retry de transport ; seuls les 8 dossiers initialement en erreur sont concernés. Cas corrigés tentés : 8 ; non tentés après arrêt : 0. Diagnostic : **one correction completed; exploratory only**. Aucune seconde correction. Qwen reprend seulement les dossiers val manquants, mêmes paramètres figés.

[FAIT] Les sorties anciennes et les nouvelles tentatives sont conservées séparément. Les ratios et latences de Llama ci-dessus utilisent les résultats corrigés quand disponibles, les originaux sinon ; le coût de la première campagne ne doit pas être effacé. Les requêtes, durées, tokens et motifs d'arrêt sont archivés. La validité d'une référence ne prouve pas la pertinence du passage. Aucune référence rejetée n'est réparée.

[FAIT] GPU RTX 3050 Laptop 4 Go, RAM Windows 15,19 Gio. Observations de chargement Ollama initiales : Llama ~6,15 Go total /2,23 Go VRAM ; Qwen ~3,82 Go total /2,29 Go VRAM. Pas de mesure de pic. Les observations par cas sont archivées.

[INTERPRÉTATION] À contexte 8192, mémoire estimée poids+KV float16+surcoût : Llama 6,08–7,08 Gio ; Qwen 3,95–4,95 Gio. Ce ne sont pas des promesses de résidence GPU. La correction Llama utilise un contexte différent, décrit ci-dessus. Les bases sont des GGUF Q4_K_M locaux ; cela n'est pas équivalent à HF NF4.

[FAIT] **Cas 2 retenu**, modèle/solution désigné : qwen.

[FAIT] Les critères de performance/couverture du cas 1 ne sont pas satisfaits, tandis que Qwen atteint le seuil JSON de 80 %. La règle demande une préparation de fine-tuning exploratoire ; elle ne démontre aucune amélioration future.

[INCONNU] Aucun adaptateur 1.01 ni journal de run retrouvé dans artifacts/ ; aucun dossier précis fourni après clarification. La phase annoncée « Kaggle terminé » ne peut pas être vérifiée : hash du dataset, seed, versions, révision et sur-apprentissage inconnus. L'adaptateur historique synthétique est interdit et n'est pas substitué.

[FAIT] L'évaluation finale unique des 21 tests, l'analyse d'un avantage d'adaptateur, les 10 logs hors distribution, la fusion/GGUF et l'intégration ne sont pas exécutés. Le test reste fermé afin de conserver son usage unique pour la comparaison complète. Aucun modèle choisi n'est activé dans l'application.

[INTERPRÉTATION] Limites : petite validation, biais de position, contamination possible de LogChunks, corrélation par dépôt, contextes trop longs et tâche différente du profil de classification ancien. Les intervalles ne rendent aucun résultat démontré. L'anomalie SHA256 de l'ancien corpus synthétique reste une limite de traçabilité, sans réutilisation.

## Reproduction

```powershell
python -m unittest discover -s tests_extraction101 -v
python -m training_kaggle.evaluate_extraction101_baselines --data data/1_01 --out artifacts/extraction101-baselines-reproduction
```

[FAIT] Ne pas relancer les générations pour reproduire les scores. Les sorties val et fichiers decision.json contiennent les données calculées ; leurs hashes sont dans le manifeste. Le script close_extraction101_stage4 peut recalculer dans une copie neuve en l'absence de son fichier decision.json. Aucune commande d'installation exécutée.

## Blocage du run exploratoire et notebook

[FAIT] Le cas 2 est retenu par les scores val, mais le budget fige ne laisse que 63 train et 18 val pour une cible citation JSON complete de 512 tokens. 14 des 112 cibles train depassent cette limite ; 49 cas train sont non utilisables selon la combinaison des budgets. Le seuil d'arret <100 train reste applicable : aucune baisse decidee automatiquement. Le notebook prepare s'arrete AVANT installation et entrainement. Il ne constitue pas un run Kaggle termine.

[FAIT] Paquet : kaggle-profile101-exploratory/profile101.ipynb et dataset-train-val-only.zip ; ce dernier contient seulement train.jsonl, val.jsonl et manifest.json. Test absent. La syntaxe des quatre cellules de code et du driver est verifiee localement ; smoke/memoire/Kaggle non executes. Les commandes exactes et fichiers a rapatrier sont dans README.md.

[FAIT] Reference finale coherente du garde-fou inclut les abstentions sans citation : pour Llama, 14/20 = 11 abstentions coherentes + 3 spans acceptes. Ce nombre ne represente pas 14 passages extraits. Controle textuel independant des citations finales : Llama 3 presentes/4 citees ; Qwen 8 presentes/17 citees, malgre ses 17 rejets de contrat.

[FAIT] llama_minus_tfidf : difference F1 -0.473 ; IC apparie par projet [-0.705410508929441, -0.1568760538214929]. Ces comparaisons ne justifient pas un resultat demontre.

[FAIT] qwen_minus_tfidf : difference F1 -0.507 ; IC apparie par projet [-0.7265341305645027, -0.1568760538214929]. Ces comparaisons ne justifient pas un resultat demontre.

[FAIT] llama_minus_qwen : difference F1 0.034 ; IC apparie par projet [0.0, 0.07207792207792207]. Ces comparaisons ne justifient pas un resultat demontre.


## Decision utilisateur finale du 13 octobre 2026

[FAIT] Seuil de 100 conserve ; fine-tuning 1.01 arrete par l'utilisateur apres le compte de 63 train admissibles. Le cas 2 de la regle de validation reste consigne et n'est pas reetiquete cas 3. Notebook prepare mais abandonne : ne pas lancer. Aucun entrainement, aucun adaptateur, test ferme.

[INTERPRETATION] Solution proposee : TF-IDF-lignes + validation et repli, prototype exploratoire. Plan d'integration et diff minimal dans finish-validation/plan-integration-non-applique.md ; aucune edition backend/front appliquee.
