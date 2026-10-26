# Kaggle 1.01 — préparation, non exécutée

[FAIT] Blocage avant lancement : 63 train exploitables avec prompt≤7680 et sortie JSON complète≤512, sous le seuil d'arrêt 100. Le notebook s'arrête dans sa première cellule ; aucun paquet installé. Ne pas lever ce contrôle sans décision explicite utilisateur. Si un seuil ou budget est revu, documenter un addendum et conserver les fichiers figés.

[FAIT] Après résolution explicite du blocage :

1. Créer un Dataset Kaggle privé depuis dataset-train-val-only.zip (le dossier 1_01 contient train.jsonl, val.jsonl, manifest.json). Ne jamais uploader test.jsonl pour ce notebook.
2. Importer profile101.ipynb et attacher ce Dataset. Choisir GPU T4, Internet activé. CUDA_VISIBLE_DEVICES=0 limite le processus à une T4, même si deux sont proposées.
3. Examiner la commande exacte d'installation dans le notebook. L'installation est isolée dans /kaggle/working/profile101-environment/venv ; aucune installation locale effectuée.
4. Run All : vérification des hashes, versions, budget complet et perte masquée ; smoke 30 steps, sauvegarde ; rechargement d'une base neuve ; run 3 epochs maximum avec early stopping sur val. Un échec interdit de continuer silencieusement.
5. Rapatrier training.log, install.log, process-result.json et dossier idp101-* complet : run-manifest.json, length-audit.json, BLOCKED.json si présent, smoke/full loss-history.json et courbes, metrics.json, full/adapter, tokenizer, validation-raw.json et SHA256.json.

[INCONNU] Le smoke, mémoire, durée et compatibilité runtime Kaggle ne sont pas encore testés. La validation locale Ollama Q4_K_M et l'entraînement HF NF4 sont différents ; aucun gain présumé. Ce paquet n'est pas un résultat de fine-tuning.

[FAIT] Commande d'installation exacte (générée dans le notebook, pas exécutée ici) :

```text
python -m pip --python /kaggle/working/profile101-environment/venv/bin/python install --no-cache-dir torch==2.8.0 transformers==4.56.2 trl==0.23.1 peft==0.17.1 datasets==4.0.0 accelerate==1.10.1 bitsandbytes==0.47.0 numpy==1.26.4 jsonschema==4.23.0 matplotlib==3.10.6
```

## Decision utilisateur finale du 13 octobre 2026

[FAIT] Seuil de 100 conserve ; fine-tuning 1.01 arrete par l'utilisateur apres le compte de 63 train admissibles. Le cas 2 de la regle de validation reste consigne et n'est pas reetiquete cas 3. Notebook prepare mais abandonne : ne pas lancer. Aucun entrainement, aucun adaptateur, test ferme.

[INTERPRETATION] Solution proposee : TF-IDF-lignes + validation et repli, prototype exploratoire. Plan d'integration et diff minimal dans finish-validation/plan-integration-non-applique.md ; aucune edition backend/front appliquee.
