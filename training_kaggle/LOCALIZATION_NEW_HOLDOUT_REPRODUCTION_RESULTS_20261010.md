# Reproduction du holdout Defects4J neuf — 2026-10-10

## Résultat

[FAIT] Le kernel privé Kaggle CPU `chamsdl/idp-defects4j-new-holdout-reproduction-v1`
version 4 a terminé avec `runner_returncode=0`. Il a traité les 24 identifiants
réservés sans en ajouter ni en retirer : Compress 8/8, Jsoup 8/8, Time 8/8.
Les 24 statuts sont `reproduced`, les identifiants correspondent exactement à
la file réservée et `failures.jsonl` contient zéro ligne.

[FAIT] Le statut `reproduced` signifie que le test déclencheur officiel a échoué
sur le checkout buggy dans l'environnement observé. Il ne certifie pas que les
traces locales ont la même forme que les traces historiques, ni que le fichier
touché par le patch est causal.

[FAIT] Le précontrôle a confirmé la file (24 lignes), Defects4J à la révision
`8c16da8230843cdc918eaf4ddb449637f02b83c6`, Temurin JDK `11.0.32.1` et les
empreintes prévues. Les limites étaient celles du script existant : 600 s pour
checkout, 600 s pour compile et 300 s pour test par cas. Aucun patch ni label
n'a été ouvert; aucun modèle n'a été exécuté ou entraîné; `approved_rows=0`.

## Artefacts et empreintes

- Kernel Kaggle : <https://www.kaggle.com/code/chamsdl/idp-defects4j-new-holdout-reproduction-v1>
- Archive des preuves : `results/defects4j-new-holdout-repro-v1-completed/new-holdout-reproduction/new-holdout-reproduction-artifacts.zip`
- SHA256 de l'archive : `76306115a14a1dd2fa1e0bd02708376c6cd707cbc8a59452be6e06a5e88a53ec`
- SHA256 du manifeste des reproductions : `4edba788d6163050cd2bbf077e275506a9748c9cc60a0ac24d92bba5ad50cbfd`
- SHA256 des 24 fiches : `69404012cf04170334519be6c8bb1abee9af0149fb3876c6f76446c6b16fe3be`
- SHA256 de la file réservée : `349e8d9d1758b6c27a3ca1bd25baa5dfeb0a0c1eb6d469ba53eaa4dc19bd1a78`
- SHA256 du script exécuté : `82a1af30018bc091f92f007c2bfaa1d0d69d60c90dd346e289211e2114faa955`
- SHA256 du JDK vérifié : `5c3f68887c325d36d852ba534303e1f5f1f5cae7d6cc1e951d73e0d8e98a058d`
- SHA256 du notebook version 4 : `b7a5f4a1427656bb7233dbccd641aa29ef12811e712cec2a25d1defadbf2e871`

L'archive contient les traces, candidats issus des traces, journaux de commandes,
métadonnées et manifestes. Elle n'inclut pas les worktrees volumineux. Le test
de contenu a trouvé zéro chemin `worktree` et zéro nom contenant `patch`,
`target` ou `reference` dans cette archive.

## Tentatives techniques

[FAIT] La version 1 s'est arrêtée sur une URL JDK 404, avant checkout. La
version 3 a téléchargé et vérifié le JDK mais cherchait le mauvais nom de
répertoire, également avant checkout. La version 2 est en état `ERROR`, mais
ses sorties ne sont pas récupérables : l'étape atteinte dans cette tentative
reste `[INCONNU]`. Les sorties disponibles des tentatives sont conservées sous
`results/defects4j-new-holdout-repro-attempt1/` et
`results/defects4j-new-holdout-repro-attempt3/`; la version 4 constitue la
reproduction complète vérifiée.

## Suite

[INTERPRÉTATION] Construire maintenant les messages visibles du modèle depuis
les tests, traces, candidats par pile et sources buggy, puis ajouter les
distracteurs BM25 selon le constructeur préenregistré. Garder les patches hors
de cette étape; auditer les champs oracle, la présence d'au moins trois chemins
distincts et la longueur tokenisée de chaque prompt avant de figer une nouvelle
campagne. Les 24 reproductions ne sont pas encore des exemples de benchmark
prêts à inférer.
