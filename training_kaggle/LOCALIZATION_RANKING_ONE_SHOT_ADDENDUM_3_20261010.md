# Addendum n°3 — seuil de longueur et conduite du précontrôle (2026-10-10)

Cet addendum complète le protocole de classement et ses addenda n°1 et n°2,
sans modifier leur texte. Il porte seulement sur la décision de poursuivre
l'évaluation gelée des 18 cas selon les longueurs exactes de prompts et sur le
traitement des prompts trop longs. Il ne change ni le modèle, ni la consigne B,
ni les paramètres de génération, ni la limite de 4096 tokens, ni la règle de
décision des métriques.

## Seuil préalable

Compter les prompts B des 18 entrées avec le tokenizer et le gabarit de
conversation déjà gelés, sans charger les poids du modèle, sans ouvrir de
référence et sans générer.

- Si au moins 12 des 18 prompts font au plus 4096 tokens, poursuivre avec le
  one-shot : modèle et révision gelés, base seule, consigne B inchangée,
  `temperature=0`, graine 42, `max_new_tokens=512`, NF4 et limite de prompt
  4096. Les prompts au-dessus de la limite sont « non évaluables pour le
  modèle », restent rapportés dans la cohorte et ne sont ni tronqués ni
  remplacés.
- Si moins de 12 prompts font au plus 4096 tokens, ne pas lancer le one-shot
  des 18 et ne pas relever la limite. Passer à la préparation prévue pour
  l'option B, sans ouvrir ni évaluer la cohorte scellée de 24 cas. Toute
  évaluation de ces 24 cas attend une validation distincte.

## Correction du précontrôle

Le protocole et l'évaluateur précédents prescrivaient d'arrêter la campagne dès
qu'un prompt dépassait 4096 tokens. Pour cette campagne, cette instruction est
remplacée par la règle suivante : pré-calculer et enregistrer les 18 longueurs ;
marquer individuellement chaque prompt de plus de 4096 tokens « non évaluable
pour le modèle » et continuer le précontrôle des autres entrées. La génération
est exécutée une seule fois pour les seuls prompts admissibles. Chaque cas trop
long reste dans les comptes de cohorte et est décrit séparément. Aucun prompt
n'est tronqué, modifié ou raccourci pour franchir la limite.

Cette correction concerne le flux de contrôle avant génération ; elle est
décidée sans consulter aucune sortie de modèle. Le script d'évaluation doit
être mis en conformité avec cet addendum avant un lancement. Si le seuil de 12
n'est pas atteint, aucune génération ne sera lancée et aucune modification du
script de génération ne sera nécessaire.

## Calcul et conservation

Le rapport de précontrôle donnera, pour chaque incident, le nombre exact de
tokens de prompt et le statut (`eligible` ou `non_evaluable_prompt_too_long`),
puis les nombres admissibles par projet et au total. Il indiquera que les poids
du modèle n'ont pas été chargés, que les références n'ont pas été ouvertes et
que seules des opérations tokenizer ont été effectuées. Les sorties et rapports
antérieurs restent intacts.

Le seuil, la correction « marquer non évaluable et continuer » et les paramètres
ci-dessus sont gelés avant le calcul des 18 longueurs. Aucun résultat de modèle
ne peut servir à les réviser.
