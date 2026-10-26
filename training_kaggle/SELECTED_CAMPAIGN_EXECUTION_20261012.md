# Campagne des 16 profils — point d'exécution du 12 octobre 2026

[FAIT] Le lancement groupé a été exécuté avec `--submit-ready`. Résultat :
16 profils contrôlés, 1 soumission antérieure conservée sans doublon (1.07),
15 profils bloqués faute de corpus admis dans le registre. Aucun entraînement
supplémentaire n'a été soumis par cette commande.

Le run 1.07 était encore `QUEUED` au contrôle Kaggle de ce tour. Son succès GPU
et son résultat d'évaluation restent inconnus.
https://www.kaggle.com/code/chamsdl/idp-profile-1-07-qlora

## Automatisation prête

Script : `run_selected_campaign.py`. Registre :
`selected-campaign-registry-20261012.json`.
Résultats : `selected-campaign-execution-20261012/campaign-status.json` et
`SHA256.json`. Les motifs de blocage sont enregistrés séparément pour chaque profil.

La campagne vérifie l'admission, les partitions, la provenance, les références,
les empreintes du corpus, le comptage exact des tokens et le budget de génération.
Elle refuse un rapport de tokens périmé et ne duplique pas une soumission
enregistrée. Elle ne parcourt pas les cohortes d'évaluation scellées.

Une fois un corpus vérifié ajouté au registre, le même lancement peut préparer
et soumettre les profils devenus prêts dans un NOUVEAU dossier de résultats :

```powershell
python -m training_kaggle.run_selected_campaign --registry training_kaggle/selected-campaign-registry-20261012.json --out training_kaggle/selected-campaign-execution-NOUVELLE_DATE --submit-ready
```

[FAIT] 14 tests ciblés passent, notamment l'absence de double soumission,
l'absence d'upload pour les données manquantes et le refus de mesures périmées.
Les tests n'exécutent pas le GPU et ne prouvent pas la qualité des modèles.

## Ce qui empêche les 15 autres fine-tunings

[FAIT] Le corpus historique `tool-distillation-v1` contient des scénarios
synthétiques partagés entre partitions et les anciennes sélections. Il ne
constitue pas un corpus fiable de cas réels pour les 16 sélections actuelles.
RCAEval concerne des fautes injectées de services, avec des contrats et cibles
spécifiques ; il ne peut pas être transformé automatiquement en annotations
fiables des autres tâches. Les références de tests scellés restent exclues.

[INTERPRÉTATION] La rapidité peut venir du lancement automatique des profils
prêts et du partage d'une même base Qwen. Elle ne remplace pas les observations
CI, les mesures de couverture, les DAG/durées et les politiques nécessaires à
chaque tâche. Soumettre 15 copies de fixtures donnerait 15 fichiers adaptateurs,
sans démontrer une amélioration utile ; cela n'a pas été fait.

La prochaine opération nécessaire est l'acquisition et la transformation de
corpus adaptés, avec mesures exécutées et sources empreintées. Pour chaque profil,
le LLM restitue les calculs spécialisés ; il ne remplace ni scanner, ni mesure
de couverture, ni calcul de chemin critique. Le détail des quatre remplacements
est dans `SELECTED_REPLACEMENTS_FINETUNING_20261012.md`.

[INCONNU] Aucune performance supplémentaire, aucun délai total garanti ni
disponibilité de GPU pour 16 kernels ne sont établis. Aucun adaptateur candidat
n'est activé dans l'application. Statut : prototype.
