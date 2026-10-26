# Profil 2.03 — préparation et admission

## Travail réalisé

- Audit des 74 dossiers train : tests déclencheurs et types d'exception
  correspondent aux traces officielles sur 74/74 ; messages exacts 65/74.
- Hashes des sources et traces, extraits et identifiants de preuves : 74/74.
- Notices de projet retrouvées et conservées sur 74/74, y compris les
  ressources META-INF et le sous-projet Gson. Leur présence ne suffit pas
  à approuver toutes les conditions d'utilisation.
- Screening ciblé de secrets sans détection : 74/74, sans garantie exhaustive.
- Page de revue `datasets/localization-technical-audit-v3/review.html` et
  `review_decisions_template.json` avec toutes les décisions pending.
- Nouveau contrat `localization_contract.py` et trainer
  `train_localization_qlora.py`, séparés du régime SFT historique.
- Notebook privé préparé dans `submission-localization-reviewed-preparation-v1`.
  Il n'a pas été soumis : aucun corpus n'est encore admis.

## Admission effective

0 dossier admis ; 74 à relire (41 propositions de candidat, 33 propositions
d'abstention) ; 12 cas train non reproduits dans le délai prévu.
Les absences de couverture ne deviennent pas des labels certains.
Neuf signatures de message sont à examiner en priorité : Codec-1, Codec-8,
Csv-6, Gson-3, JacksonCore-1, Lang-6, Lang-8, Math-2, Math-3.
Les différences ne constituent pas automatiquement une mauvaise reproduction.

Les 74 cas, y compris ceux dont les contrôles techniques passent, nécessitent
la revue des réponses et de leur admission. Aucun reviewer n'est inventé.
Le prompt demandé exige cette revue avant lancement ; ce n'est pas une
nouvelle demande d'autorisation générale ni une approbation simulée.

## Longueurs et configuration initiale

Mesures du tokenizer sauvegardé : minimum 1124, médiane 2963, maximum 39799
tokens pour les conversations proposées. 13/74 tiennent dans 2048 tokens.
Les 61 autres nécessitent une sélection documentée des preuves ou une autre
configuration explicitement testée. Aucune troncature silencieuse.

Point de départ après admission : NF4, r=8/alpha=16, q/k/v/o, batch 1,
accumulation 8, learning rate 1e-4, deux epochs et seed 42. Ces valeurs
limitent les paramètres entraînables ; elles ne constituent pas un optimum.
Le gain doit être mesuré sur validation. Le trainer rejette les conversations
trop longues et les annotations non admises. Un essai de deux étapes précède
la campagne complète. L'attention custom d'inférence n'est pas utilisée :
le trainer utilise eager/autograd avec une longueur bornée. Aucun essai GPU
d'entraînement n'a été exécuté faute de corpus admis.

## Contrôles et suite

Cinq tests du contrat passent : exemple synthétique valide, refus des
brouillons, refus des projets held-out, des références de correctif en entrée
et des fichiers cibles inconnus. Les cellules du notebook compilent ; le
précontrôle refuse un corpus vide. Les fixtures de tests ne sont pas des
approbations réelles.

Un nouveau lot de 24 identifiants est réservé dans
`datasets/defects4j-new-holdout-reservation-v1/reservation.json`, au sein des
projets test historiques, sans intersection avec les 134 premiers dossiers.
Sélection par hash figée, aucun code, correctif ou résultat modèle examiné
pour ces nouvelles cibles. Ce lot reste à reproduire et annoter ; il demeure
un benchmark public potentiellement connu du préentraînement.

Prochaine étape concrète : examiner la page de revue et les neuf différences,
curer les longues entrées, puis convertir les seules réponses explicitement
admises au contrat localization-reviewed-v1. Préparer également des exemples
validation admis ; ne pas réaffecter les cas train pour combler ce besoin.
Seulement ensuite : précontrôle, essai GPU, entraînement, comparaison base/
adaptateur et test du nouveau lot. Les résultats historiques restent intacts.
