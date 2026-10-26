# Profil 1.07 — correction du smoke et nouveau corpus réel

[FAIT] Le journal du kernel version 2 montre l'arrêt au premier contrôle de
gradients : `Missing or nonfinite adapter gradients`, avant toute étape
d'optimisation réussie. Le message affiché dans le notebook est seulement le
wrapper de cet échec. Les fichiers récupérés sont conservés dans
`results/selected-107-public-tool-attempt2-20261012/`.

[INCONNU] Cet ancien message ne permet pas de distinguer gradients absents et
non finis. [INTERPRÉTATION] Le loss scaling AMP float16 est une cause plausible,
mais n'est pas démontré par ce journal.

## Modification technique

[FAIT] Le trainer distingue maintenant ces deux défauts et écrit un diagnostic
par étape dans `gradient_checks.jsonl`. AMP du Trainer et son loss scaling sont
désactivés. La base reste NF4 double quantification avec calcul float16 des
kernels bitsandbytes, tandis que les poids LoRA préparés restent en float32.
Le refus de gradients non finis/nuls/absents, le smoke de deux étapes,
la sauvegarde et le rechargement restent obligatoires. La correction n'a pas
été validée localement sur un GPU ; sa réussite doit être mesurée sur Kaggle.

## Données utilisées par la nouvelle version

[FAIT] GitBugs, dépôt des auteurs `av9ash/gitbugs`, révision figée
`eadf2d6794990a1aaa26d0ae15391f29f8969301`.
La licence CC BY 4.0 est déclarée dans son README, conservé avec attribution.
Les CSV de rapports et de liens de doublons ont été téléchargés et empreintés.
Sources : https://github.com/av9ash/gitbugs/ ; https://arxiv.org/abs/2504.09651.

[FAIT] Répartition disjointe par projet :

| Partition | Projets | Exemples |
|---|---|---:|
| Train | Cassandra et Hadoop | 191 |
| Validation | HBase | 51 |
| Test | Spark | 64 |

Les rapports et liens de doublons proviennent du dataset, sans faux nom de
reviewer. `synthetic=false` décrit les rapports réels ; les explications restent
explicitement des gabarits prudents, sans annotation humaine. L'admission
spécifique `gitbugs_duplicate_links` vérifie les liens publiés ; elle ne fait
pas passer ces exemples pour des conversations approuvées humainement.

[FAIT] Le protocole de construction est écrit avant l'acquisition des rapports
et références dans `PROTOCOL.json`. Une requête par composante de doublons,
avec un lien direct vers un rapport créé antérieurement. Quatre autres rapports
antérieurs de composantes différentes servent de distracteurs ; leur ordre est
mélangé par SHA256 avec graine 42. Résolution, statut, priorité et descriptions
sont absents des prompts. Les titres contenant un marqueur explicite de doublon
ou un motif de confidentialité sont exclus avec motif conservé.

Les résumés sont plafonnés à 512 caractères, avec indicateur explicite ; ceci
est une sélection de contenu déclarée, pas une troncature silencieuse du
tokenizer. Les 306 conversations respectent 2 048 tokens et le budget de sortie
512 : maximum de prompt mesuré 573 tokens, sans chargement de modèle.

[FAIT] Les tests de provenance, séparation des projets, refus d'une cible non
liée mais pourtant présente parmi les candidats, schéma et transport d'octets
passent. Commande ciblée :
`python -m unittest training_kaggle.test_gitbugs_corpus training_kaggle.test_profile_campaign training_kaggle.test_tool_distillation -q` (14 tests).

## Portée et limites

- Rapports de bugs logiciels, pas des tickets d'incidents de production.
- Liens du dataset sujets à du bruit ; aucune validation experte ajoutée.
- Le candidat lié est inclus par construction : choix parmi cinq documents,
  pas mesure de rappel sur l'ensemble d'un historique.
- Distracteurs sans lien connu, pas des négatifs validés par un humain.
- Exemples positifs uniquement : ce corpus ne valide pas l'abstention.
- Explications de supervision templatisées ; leur pertinence sémantique n'est
  pas évaluée par une simple égalité d'identifiants.
- Contamination du pré-entraînement et modification ultérieure des titres
  possibles ; aucun historique exact du texte à la date d'ouverture revendiqué.

## Soumission

[FAIT] Le paquet `submission-selected-107-gitbugs-v1/` a été accepté comme
version 3 le 12 octobre à 10:51 UTC :
https://www.kaggle.com/code/chamsdl/idp-profile-1-07-qlora.
Il conserve les paramètres Qwen 4B exact/rang 8/alpha 16/taux 1e-4/deux époques,
avec la modification technique de précision décrite ci-dessus. Aucun résultat
de la nouvelle version n'est encore affirmé. Les données précédentes restent
conservées mais ne sont pas utilisées par cette version.

[FAIT] La campagne des quinze autres profils, déjà soumise, demeure une campagne
de scénarios synthétiques. Le changement de dataset décrit ici porte seulement
sur 1.07 ; il ne transforme pas les autres profils en modèles entraînés sur
des cas réels. Aucun de ces adaptateurs n'est activé dans l'application.

Statut : prototype. Prochaine vérification : smoke, gradients, rechargement,
train et comparaison des citations choisies base/adaptateur sur Spark.
