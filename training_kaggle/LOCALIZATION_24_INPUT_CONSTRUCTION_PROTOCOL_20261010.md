# Protocole de construction des entrées — holdout Defects4J de 24 cas

Date de gel du protocole : 2026-10-10 (Africa/Tunis)
État : préenregistré avant construction des entrées. Aucune entrée de benchmark
n'a encore été construite avec ce protocole ; aucune génération ou évaluation
de modèle n'est autorisée par ce document.

## Périmètre et cohorte

[FAIT] La cohorte réservée comprend 24 reproductions Defects4J : huit Compress,
huit Jsoup et huit Time, à la révision `8c16da8230843cdc918eaf4ddb449637f02b83c6`.
Les identifiants sont dans `datasets/defects4j-new-holdout-reproduction-v1/
reproduction_queue.jsonl`. Ce protocole ne modifie ni les entrées ni les
protocoles du one-shot antérieur.

[FAIT] La cohorte reste fixe : ne sélectionner, remplacer ou exclure aucun cas
selon une cible de patch, son rang, ou un résultat de modèle. Les 24 cas sont
conservés dans l'inventaire même si un cas ne peut finalement pas être évalué
pour le classement.

## Construction du pool de candidats

1. Pour chaque cas, constituer le pool uniquement à partir des chemins visibles
   à l'opérateur dans (a) la trace d'erreur locale, (b) les fichiers des tests
   échoués et (c) les fichiers de production du même paquet que les classes
   nommées dans ces traces/tests. Le paquet est déterminé depuis les déclarations
   de package des sources et les noms pleinement qualifiés des classes visibles.
2. Conserver la provenance de chaque candidat (`error_trace`, `failed_test` ou
   `same_package`) et dédupliquer les chemins normalisés. Si un chemin a plusieurs
   provenances, les conserver toutes dans les métadonnées non fournies au modèle.
3. Ne jamais lire ni utiliser patch, fichier modifié, référence, étiquette faible,
   résultat de localisation antérieur ou rang de récupération pour proposer ou
   sélectionner un candidat. Ne pas utiliser BM25 pour construire le pool.
4. Les cas restent inclus même si le pool est vide ou la cible faible est absente.
   Après gel des sorties et ouverture des références, si aucun fichier touché
   par le patch ne figure dans le pool, signaler le cas « non évaluable pour le
   classement » ; le compter séparément et ne pas le retirer de la cohorte.
   Cette cible reste une étiquette faible, pas une vérité causale.

## Sélection, ordre et audit d'absence de fuite

[FAIT] La sélection des cas est déjà fixée par la file de réservation ; aucune
sélection additionnelle ne sera faite à partir de la position de la cible.

Avant tout scoring, effectuer et archiver un audit d'absence de signal
structurel après l'ouverture des références : vérifier si le lien entre cible
faible et candidat est prédit par sa position, longueur d'extrait, nom de fichier,
chemin, ordre d'origine ou métadonnée. Les candidats seront triés par chemin
normalisé avant mélange, puis mélangés indépendamment par cas avec `random.Random`
et la graine entière `20261010`. Consigner l'ordre pré-mélange, l'ordre final,
la version Python et l'algorithme utilisés dans les artefacts privés d'audit.
Retirer tout rang de récupération ainsi que les métadonnées de provenance des
messages utilisateur. Si un signal structurel lié à la cible est détecté, le
rapporter comme limite avant les scores ; ne pas modifier le pool ou retirer des
cas après observation.

## Messages, longueur et baselines

Construire les messages uniquement avec les éléments autorisés ci-dessus et le
gabarit versionné prévu pour cette future campagne. Mesurer la longueur exacte
avec le tokenizer de la révision Qwen fixée pour la campagne avant inférence.
Budget maximal de prompt : 4096 tokens. Tout prompt qui le dépasse est marqué
« non évaluable — dépassement de longueur », conservé dans la cohorte et jamais
tronqué silencieusement. Conserver le compte exact par cas et l'empreinte du
tokenizer/configuration.

BM25 n'est pas utilisé pour former le pool ; il peut être rapporté comme
classement baseline sur le pool gelé. Ce baseline compare des rangs dans le même
pool, mais ne constitue pas une source indépendante de candidats. Si une étape
ultérieure utilise BM25 pour proposer ou filtrer des candidats, BM25 sera alors
explicitement déclaré non indépendant et ne sera pas présenté comme baseline
indépendante. Les autres baselines éventuelles doivent également utiliser le
même pool gelé.

## Budget de candidats et d'extraits — addendum 2026-10-10

Avant la construction des entrées finales des 24 cas, le budget est fixé à au
plus **7 chemins candidats par cas** et **320 tokens par extrait de candidat**.
Ces plafonds ont été choisis uniquement à partir des longueurs des artefacts
`candidates.json` déjà conservés pour la cohorte, tokenisés avec le tokenizer de
la révision Qwen fixée. L'audit sans références est consigné dans
`LOCALIZATION_24_BUDGET_LENGTH_AUDIT_20261010.json` : 24 cas inspectés,
18 listes trace-candidates vides, maximum observé de 7 candidats; 24 extraits
mesurés, médiane 240 tokens, percentile 90 (nearest-rank) 281, maximum 330.
Le plafond 320 conserve intégralement 23 des 24 extraits observés. Ni cible,
patch, étiquette, position de cible ou rang de récupération n'a servi à choisir
ces plafonds.

Si le pool autorisé dépasse sept chemins, le garder selon l'ordre déterministe
de provenance `error_trace`, puis `failed_test`, puis `same_package`, avec
chemin normalisé lexicographique pour départager au sein d'une provenance;
retirer les doublons, puis mélanger les candidats retenus avec la graine déjà
fixée. Cette règle ne consulte aucune référence. Les extraits dépassant 320
tokens sont réduits à une fenêtre contiguë de 320 tokens autour du symbole ou
de la ligne cités dans les traces/tests visibles; pour un candidat de même
paquet sans ancre citée, utiliser les 320 premiers tokens de l'extrait de
méthode. Le compte est consigné avant sérialisation. Cette réduction d'extrait
est une transformation de construction préenregistrée; elle ne permet jamais
de tronquer silencieusement le prompt final. Après assemblage, mesurer le prompt
complet avec le tokenizer figé : au-dessus de 4096 tokens, le cas reste dans la
cohorte et reçoit le statut « non évaluable — dépassement de longueur ».

Les 24 cas restent scellés : ce budget ne constitue pas une validation de
campagne, ne construit pas les entrées et n'autorise aucune évaluation de
modèle. Une campagne ultérieure exige une validation explicite distincte.

## Gel et ouverture des références

Avant toute inférence, écrire les entrées finales dans un nouveau dossier
versionné, calculer le SHA256 de chaque fichier et du manifeste, et consigner la
révision source, la graine, le tokenizer, le budget, le gabarit et les paramètres
de sérialisation. Ne jamais écraser les anciens artefacts. Garder fermés patchs,
fichiers de référence et cibles faibles jusqu'à ce que toutes les sorties brutes
de la campagne soient enregistrées, gelées et hachées. L'audit structurel cible
/ chemins / noms / longueurs et le calcul des métriques sont effectués seulement
après ce gel, dans cet ordre.

## Limites préenregistrées

- Contamination possible : des éléments Defects4J peuvent être présents dans le
  pré-entraînement de Qwen ; elle ne peut pas être écartée par ce protocole.
- Les cas d'un même projet sont corrélés. Un bootstrap par cas ignore cette
  dépendance intra-projet et peut donner des intervalles trop optimistes ;
  rapporter aussi les résultats séparément par projet et ne pas tirer de
  conclusion fiable pour un projet ayant trop peu de cas.
- Le chevauchement avec un fichier touché par le patch est une mesure de
  supervision faible et ne valide pas la causalité.
- Les résultats ne justifieront pas à eux seuls une affirmation d'expertise ni
  une activation de route.

## Autorisation

Ce document autorise uniquement la préparation future des entrées selon ces
règles. Il n'autorise pas une génération, une évaluation Kaggle, une lecture
anticipée des références, une modification de la consigne B, de la route, du
garde-fou ou des protocoles gelés précédents. Toute campagne de modèle nécessitera
un plan distinct et l'autorisation requise.
