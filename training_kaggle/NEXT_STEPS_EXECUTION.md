# Suite de la préparation Qwen

La reproduction v3 reste active : les cas terminés sont repris sans les
réexécuter et les tentatives interrompues sont archivées. Les dépassements
de délai sont conservés comme timeout. Les projets de test restent figés.

Le script de campagne inclut désormais, après toutes les reproductions :
enrichissement des candidats, audit des preuves, brouillons d'annotation,
page HTML de revue et comparaison technique des traces. Un script déjà
chargé avant cette modification peut nécessiter ces commandes après sa fin.

Les 17 décisions humaines initiales sont préparées dans
datasets/defects4j-annotation-drafts-v1/human_decisions.json. Elles restent
pending. Pour chaque cas revu, renseigner le reviewer, la date avec fuseau,
la justification, le support des preuves et les vérifications de licence et
de confidentialité. La réponse corrigée peut être inscrite dans response ;
Chart-1-revised.json et Chart-2-revised.json restent des propositions séparées.

Importer les décisions explicites :

```powershell
python -m training_kaggle.apply_human_reviews --source training_kaggle/datasets/defects4j-annotation-drafts-v1/annotation_drafts.jsonl --decisions training_kaggle/datasets/defects4j-annotation-drafts-v1/human_decisions.json --out training_kaggle/datasets/defects4j-human-reviewed-v1
```

L'import refuse les sources modifiées et les approbations sans auteur,
justification, date, label de support et vérifications requises. Aucun nom
humain n'est généré. Les packets approuvés doivent encore être convertis au
schéma de formation ; le contrat evidence-review-v1 n'est pas silencieusement
assimilé au contrat historique du Trainer.

Les comparaisons E0/E1/E2 puis E3 exigent les mêmes entrées, versions,
paramètres de génération et métriques, avec un test figé non utilisé pour
ajuster les prompts. Pour l'instant le lot de 17 dossiers comporte 9 train,
8 validation et aucun test. Aucun nouveau fine-tuning Public-Reviewed n'est
lancé avant la constitution et l'approbation de ce corpus.
