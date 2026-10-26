# Comparaison Qwen — benchmark figé Defects4J

Notebook privé soumis le 10 octobre 2026, version 1 :
https://www.kaggle.com/code/chamsdl/idp-qwen3-frozen-comparison-v1

La version 1 a échoué avant l'inférence : elle supposait que chaque notebook
source était monté directement sous `/kaggle/input/<slug>`.
Version 2 : recherche récursive des configurations sous `/kaggle/input`,
identification par le slug source dans les composants du chemin, sélection
exclusive du dossier final `adapter` avec ses poids safetensors. Les
checkpoints sont exclus ; absence et ambiguïté produisent un inventaire
diagnostique. Tests locaux réussis pour montage imbriqué, exclusion de
checkpoint, source absente et doublon. Les entrées, références, prompt et
paramètres d'inférence sont conservés.

La version 2 a trouvé les deux adaptateurs mais son contrôle préalable a
refusé l'empreinte des entrées : la sérialisation textuelle du bundle avait
normalisé les fins de ligne CRLF en LF. Version 3 : les fichiers figés sont
transportés en base64 depuis leurs octets originaux et restaurés par
`write_bytes`. Aucun hash attendu n'a été remplacé et le garde d'intégrité
reste actif. Une extraction locale complète des cellules du notebook a
confirmé l'identité binaire de tous les fichiers du benchmark ; le contrôle
`--inspect-only` a passé et une modification volontaire a été refusée.

Version 3 : les contrôles préalables et la première génération de base
(Compress-1) ont passé. La suite a échoué en attention eager par manque
de mémoire CUDA : allocation demandée 6,31 GiB, mémoire disponible 4,32 GiB
sur un GPU de 14,56 GiB. Ce résultat partiel ne constitue pas une comparaison.
Version 4 : attention SDPA pour les trois expériences, libération des tenseurs
de génération et du cache CUDA entre cas. Les données, le prompt et les
limites de génération restent identiques. La compilation du notebook et
le contrôle préalable du bundle extrait ont passé ; validation GPU en cours.
La version 4 a été soumise avec statut RUNNING vérifié.

Version 4 a aussi échoué par OOM dans SDPA (allocation 12,62 GiB,
10,32 GiB disponibles). Version 5 force EFFICIENT_ATTENTION pendant la
génération et désactive le chemin GQA natif de l'intégration Transformers,
qui utilise alors sa répétition KV existante. Le noyau math gourmand ne
peut plus être choisi silencieusement. Cette correction vise la compatibilité
T4 ; sa validation GPU dépend du nouveau run. Entrées et prompt inchangés.

Version 5 : échec « No available kernel » dans SDPA, noyau imposé indisponible.
Version 6 : attention exacte par blocs de 128 requêtes, sans matrice complète
de scores. Réutilise la construction des masques SDPA, remplace son calcul
par matmul/softmax standard. Aucune fenêtre de contexte réduite. Vérification
CPU contre PyTorch SDPA réussie : 260 tokens traversant plusieurs blocs,
attention causale, cache avec décalage des positions, décodage d'un token,
masques additif et booléen, têtes KV groupées. Tolérance atol 2e-6/rtol 2e-5
en float32 ; équivalence numérique GPU et exécution complète restent à vérifier.

Inférence uniquement : E0 Qwen3-4B-Instruct-2507 de base, E1 adaptateur
synthétique multitâche et E2 adaptateur RCAEval. Les deux campagnes sources
étaient COMPLETE lors de la soumission. Les adaptateurs proviennent de leurs
sorties Kaggle ; le notebook refuse un adapter absent ou ambigu.

Le modèle de base est figé à cdbee75f17c01a7cc42f958dc650907174af0554.
Même prompt, mêmes 18 entrées, génération déterministe, seed 42,
quantification NF4 et maximum 512 nouveaux tokens pour les trois expériences.
Les entrées dépassant 12000 tokens sont refusées, sans troncature silencieuse.
Les générations sont sauvegardées avant lecture des références de correction.

Sorties attendues dans `frozen-comparison` : `manifest.json`,
`base-generations.jsonl`, `synthetic-generations.jsonl`,
`rcaeval-generations.jsonl`, `comparison_metrics.json`.
Le journal et `process_result.json` permettent d'identifier une erreur.

Les mesures concernent les fichiers du correctif : Top-1, Top-3 et MRR.
Les sorties invalides comptent comme échecs de classement ; les abstentions
valides sont rapportées séparément. Les six cas non disponibles restent
dans le bilan de 24 cas ; Top-1 est aussi rapporté sur ce dénominateur.
Les preuves citées sont contrôlées par identifiant, sans certification de
vérité causale. La revue sémantique reste pending.

Ce schéma commun est nouveau pour les deux adaptateurs historiques.
La comparaison mesure aussi leur aptitude à suivre cette consigne ; elle
ne constitue pas une mesure isolée du bénéfice de leur entraînement initial.
Aucune adaptation du prompt après lecture des scores test n'est prévue.

Les licences, notices et sources complètes correspondant aux extraits sont
incluses sous `attribution` (Jsoup MIT, Compress et Time Apache-2.0).
Aucune annotation humaine ni admission au corpus d'entraînement n'est créée.

Contrôles locaux réussis : intégrité des entrées figées, compatibilité du
modèle de base de l'adaptateur synthétique, compilation des cellules,
rejet de fichiers inconnus et de confiances inventées, abstention valide,
JSON malformé et dénominateur des scores. Les résultats GPU ne sont pas
encore disponibles au moment de la soumission.
