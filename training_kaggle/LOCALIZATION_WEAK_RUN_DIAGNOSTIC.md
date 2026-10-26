# Diagnostic hors ligne du run localisation faible

Date : 10 octobre 2026. Ce diagnostic réutilise les huit générations archivées
du run QLoRA et les mêmes huit lignes de validation. Il n’a relancé aucun modèle
et n’a modifié ni corpus, ni générations, ni métriques historiques.

## Résultats recalculés

La métrique historique est **schéma-gated** : une réponse non conforme compte
comme une localisation manquée. Elle donne Qwen base à 4/8 (Top-1, Top-3, MRR
0,50) et l’adaptateur à 3/8 (0,375). La seule paire Top-1 discordante est
Chart-4, gagnée par la base ; aucune paire n’est gagnée par l’adaptateur.
Les trois réussites conformes communes sont Chart-6, JxPath-5 et Mockito-7.

Un diagnostic séparé compte le fichier produit même lorsque la réponse viole
le schéma. Dans cette lecture, les deux modèles ont le bon fichier patch au
premier rang dans 7/8 cas. L’adaptateur obtient Top-3 8/8 et MRR 0,9375 contre
0,875 et 0,875 pour la base, car il place aussi le fichier patch en deuxième
position pour Chart-1. Cette sortie reste invalide : l’adaptateur ne cite pas
les preuves requises. Ces nombres ne remplacent donc pas la métrique historique
et ne justifient pas d’utiliser la réponse invalide en production.

Le premier candidat de la liste pré-calculée obtient lui aussi 7/8 Top-1,
8/8 Top-3 et MRR 0,9375 contre les labels faibles. Ce repère reproduit la
performance Top-1 des deux LLM lorsqu’on ignore leur conformité. Il n’est pas
un modèle BM25 : les rangs des candidats viennent des heuristiques conservées
dans le jeu. La référence aléatoire uniforme, calculée analytiquement selon
le nombre de candidats par cas, a une espérance de 0,625 Top-1, 1,0 Top-3 et
0,8125 MRR. Un baseline Okapi BM25 sur les seuls extraits de code candidats,
avec la trace locale et les noms de tests comme requête, obtient 6/8 Top-1,
8/8 Top-3 et MRR 0,875. Il n’utilise aucune référence de patch. C’est un
baseline lexical local, pas une recherche BM25 sur le dépôt ; les cas avec un
seul candidat rendent Top-3 trivial. Avec seulement huit cas, aucune différence
n’est statistiquement concluante.

À titre indicatif, les intervalles de Wilson à 95 % sont très larges : 7/8
correspond à environ [0,53 ; 0,98], 4/8 à [0,22 ; 0,79] et 3/8 à
[0,14 ; 0,69]. Sur les sorties schema-gated, il n’y a qu’une paire
discordante (Chart-4, base seule) et aucune paire en faveur de l’adaptateur ;
le test exact de McNemar sur cette unique paire discordante donne p = 1,0.
Cela n’apporte pas d’évidence statistique de supériorité.

| Mesure | Base | Adaptateur | Premier candidat heuristique | BM25 extraits candidats |
|---|---:|---:|---:|---:|
| Schéma valide | 4/8 | 3/8 | sans objet | sans objet |
| Top-1, sorties conformes seulement | 4/8 | 3/8 | sans objet | sans objet |
| Top-1, fichier brut même si schéma invalide | 7/8 | 7/8 | 7/8 | 6/8 |
| Top-3, fichier brut | 7/8 | 8/8 | 8/8 | 8/8 |
| MRR, fichier brut | 0,875 | 0,9375 | 0,9375 | 0,875 |
| Citations non vides vérifiables par identifiant | 4/8 | 2/8 | sans objet | sans objet |

Le contrôle de citation vérifie que les identifiants cités existent dans les
preuves fournies et correspondent aux identifiants de preuves candidats. Il ne
vérifie pas que leur contenu soutient sémantiquement la localisation.

## Simulation du garde-fou « fail closed »

J’ai rejoué hors ligne le validateur de contrat existant sur les générations
archivées. Les sorties valides sont gardées ; chaque sortie invalide est
rejetée et remplacée par une abstention explicite avec liste de fichiers et
preuves vides. Aucun identifiant n’est ajouté automatiquement.

| Mesure après garde-fou | Base | Adaptateur |
|---|---:|---:|
| Réponses conformes au schéma | 8/8 | 8/8 |
| Abstentions (sorties invalides rejetées) | 4/8 | 5/8 |
| Top-1 patch faible | 4/8 | 3/8 |

Cela confirme que le garde-fou peut assurer le contrat en s’abstenant, mais
ne transforme pas les cinq réponses incomplètes en justifications vérifiées et
n’améliore pas le score de localisation. C’est une simulation sur sorties
archivées, pas une nouvelle génération avec décodage contraint.

J’ai ensuite ajouté un garde-fou plus strict pour le profil : chaque fichier
proposé doit citer l’identifiant de la preuve de code associée à ce candidat.
Il accepte 4/8 sorties de base et 2/8 de l’adaptateur ; les autres sont
converties en abstentions. Le Top-1 patch faible après ce contrôle est donc
4/8 et 2/8. Une réponse JxPath de l’adaptateur citait seulement l’identifiant
de trace, sans l’extrait candidat associé. Cette vérification établit le lien
structurel entre fichier et preuve référencée, pas que le contenu prouve
sémantiquement la causalité.

## Lecture des erreurs

- Les huit réponses sont du JSON analysable ; les erreurs portent sur le
  contrat de sortie, surtout l’absence de `evidence_ids`.
- Les huit fichiers proposés sont dans la liste autorisée. La contrainte
  de fichiers candidats est donc respectée sur cet échantillon.
- Les citations non vides passant le contrôle d’identifiants : base 4/8,
  adaptateur 2/8. Les citations non conformes ne sont pas réparées
  automatiquement.
- Le garde-fou fichier-preuve accepte 4 réponses base et 2 réponses adaptateur ;
  toute autre réponse est une abstention fail-closed.
- Les scores de fichier brut et schema-gated divergent : le problème de format
  fait perdre des points de localisation dans la métrique opérationnelle.
- Le signal de référence reste le chevauchement avec les fichiers modifiés par
  le patch, non une localisation causale vérifiée.

## Décision

Ne pas remplacer la base par l’adaptateur. Pour l’usage actuel, préférer la
base accompagnée d’une validation stricte du schéma qui rejette les sorties
incomplètes sans inventer de citations. Le classement brut suggère que le
modèle n’est pas nécessairement incapable de retrouver les fichiers du label,
mais le premier candidat heuristique égale le Top-1 brut des deux LLM et
dépasse le BM25 local en Top-1. Le BM25 est à égalité avec la base pour le MRR
brut. Le petit jeu n’établit aucun avantage du fine-tuning.

La prochaine étape utile est d’évaluer la génération avec décodage structuré ou
un validateur de sortie sur une partition de développement, en gardant séparés
validité, preuves et localisation. Ce traitement peut empêcher un JSON invalide
d’être accepté ; il ne prouve pas les citations, ne change pas un fichier choisi
et ne valide pas la causalité. Le BM25 local calculé ici reste un repère lexical
sur les candidats fournis ; il ne remplace pas une recherche sur le dépôt ni
une référence causale.

Les générations archivées ont été produites en décodage déterministe
(`do_sample=false`). Les regénérer plusieurs fois avec la même configuration
ne donnerait pas des observations indépendantes ; aucun tirage stochastique
n’a été ajouté. Pour confirmer un gain, il faut plus de projets et des labels
de localisation indépendants, idéalement causaux, puis une partition de test
jamais utilisée pour régler la consigne.

## Artefacts

- Script reproductible : `diagnose_localization_weak_run.py`
- Garde-fou d’inférence : `../model_workflow/localization_guard.py`
- Tests du garde-fou : `../model_workflow/test_localization_guard.py`
- Résultat détaillé : `results/localization-weak-patch-v1-completed-v2/diagnostic/paired-baselines.json`
- Générations originales conservées : `results/localization-weak-patch-v1-completed-v2/evaluation/`
- Rapport de l’entraînement faible : `LOCALIZATION_WEAK_SUPERVISION_V1.md`

Conclusion limitée : prototype expérimental, non expert, et non démontré
supérieur à Qwen de base. Toutes les mesures de localisation ci-dessus portent
sur le chevauchement faible avec le patch.
