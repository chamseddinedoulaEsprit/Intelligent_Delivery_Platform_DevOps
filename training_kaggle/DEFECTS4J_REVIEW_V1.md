# Sprint Defects4J Reviewed Corpus v1

Préparation réalisée le 9 octobre 2026 à partir des 134 candidats officiels
déjà récupérés, révision 8c16da8230843cdc918eaf4ddb449637f02b83c6.

## Artefacts réalisés

`datasets/defects4j-review-v1/review_packets.jsonl` contient 134 dossiers avec
tests déclencheurs et traces enregistrées officielles, références de preuves
et SHA256. Ces traces ne sont pas des reproductions exécutées sur ce PC.
Les fichiers touchés par les patches sont conservés dans target_metadata,
hors du champ input destiné au modèle. La sélection future des candidats
de code doit être indépendante des fichiers du correctif.

`manifest.json` fige les projets avant annotation : 86 cas train, 24 validation,
24 test. Test : Compress, Jsoup, Time. Validation : Chart, Mockito, JxPath.
Les autres projets sont dans train. Tous les exemples dérivés d'un bug doivent
conserver cette allocation. L'échantillon contient les premiers huit bugs
actifs au maximum par projet ; sa représentativité reste limitée.

`evidence_contract.py` propose le contrat evidence-review-v1 avec réponses
candidate ou insufficient_evidence, preuves identifiées et confiance reprise
des outils ou null. La validation ne prouve pas la vérité des explications.
Trois tests vérifient les preuves inconnues, les confiances inventées,
l'abstention et le refus d'autorisation d'exécution. Ce nouveau contrat n'est
pas encore branché sur le serveur ni sur le schéma historique train_qlora.

## Préconditions restantes

L'environnement WSL Ubuntu est accessible. Java 21, Git et Perl sont présents ;
Defects4J n'est pas installé. Préparer une installation isolée de Defects4J
et le JDK compatible indiqué par sa documentation avant les reproductions.
Ne pas changer le Java système pour cela.

Pour chaque bug : checkout officiel de la version buggy, récupération du code
et des tests, reproduction bornée et conservation de stdout/stderr et des
codes de retour. Le patch peut être utilisé pour construire la référence,
jamais comme entrée de localisation. Une méthode modifiée ne constitue pas
automatiquement une preuve de causalité.

Les 134 réponses restent pending : approved_rows=0. Il faut examiner les
licences de projets et faire relire les explications fondées sur les preuves.
Ne pas générer un nom de reviewer ou une approbation humaine automatiquement.
Les tâches de ranking exigent des candidats et jugements de pertinence
indépendants ; le seul patch officiel ne suffit pas.

## Protocole d'expérience

E0 base Qwen3-4B, E1 adaptateur synthétique, E2 adaptateur RCAEval et E3 futur
public-reviewed sont évalués sur le même benchmark figé, sans retoucher les
prompts après observation des résultats test. Rapporter Top-1, Top-3 et MRR
pour les classements de localisation, validité JSON, abstentions, preuves
citées et revue humaine des explications. E4 entraînement séquentiel reste
une expérience distincte. Aucun résultat pour E0/E3/E4 n'est encore disponible.

Le benchmark public peut être contaminé par le préentraînement du modèle :
compléter ultérieurement avec des incidents privés ou plus récents.
Cette préparation ne constitue pas un corpus SFT approuvé ni un modèle expert.
