# Benchmark de localisation — 10 octobre 2026

La campagne de reproduction des 24 cas test est terminée : 18 reproductions
et 6 délais dépassés. Compress et Jsoup comptent chacun 8 reproductions ;
Time en compte 2. Les cas Time-1, Time-2, Time-5 à Time-8 restent des
timeouts, sans conclusion sur leur cause.

Le benchmark est exporté dans `datasets/defects4j-frozen-test-evidence-v1` :

- `test-inputs.jsonl` : 18 entrées destinées au modèle, sans référence de correctif.
- `review_packets.jsonl` : dossiers avec références séparées, annotations pending.
- `freeze_manifest.json` : inventaire des 24 cas, contrôles et SHA256 des exports
  et des scripts de génération.
- `inventory.json` : audit du classement heuristique des candidats.

Jsoup-4 n'a aucun candidat de code. Il reste dans les 18 entrées ; aucune
adaptation du générateur à ce cas test n'a été effectuée.

Le classement heuristique retrouve un fichier du correctif au premier rang
sur 8/18 cas, dans les trois premiers sur 11/18, avec MRR 0,5278.
Ces mesures concernent les fichiers du correctif, pas la causalité et pas
les performances de Qwen. Les six timeouts doivent rester visibles dans
tout bilan : les 18 cas disponibles ne représentent pas les 24 cas prévus.

Les contrôles de partition test et de séparation des références ont passé.
Aucun entraînement ni aucune évaluation Qwen n'a été lancé dans cette étape.
Aucune approbation humaine n'a été créée automatiquement.

La prochaine opération est une évaluation de Qwen de base puis des adaptateurs
sur ces mêmes entrées figées, avec un protocole et un schéma de sortie communs.
Rapporter les sorties invalides, abstentions, preuves citées, Top-1/Top-3/MRR
et les cas indisponibles. Ce test ne doit jamais servir au fine-tuning ni à
l'ajustement des prompts après observation des résultats.
