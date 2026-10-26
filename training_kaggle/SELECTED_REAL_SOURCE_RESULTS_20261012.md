# Résultat réel du notebook sélectionné — 12 octobre 2026

[FAIT] `chamsdl/idp-selected-real-source-qlora` est `COMPLETE` au contrôle
du 12 octobre. Sa campagne contient un seul profil : 4.03. Le fichier
`campaign-results.json` indique un code de retour 0. Cela ne représente pas
l'entraînement des quatorze autres profils sans corpus admis.

[FAIT] Les artefacts sont récupérés dans
`results/selected-real-source-completed-20261012/idp-remaining-15-20261012T135949Z/`.
Les quatre manifestes SHA256 ont été vérifiés : 122 comparaisons de fichiers,
aucune divergence. Ces comparaisons incluent des fichiers contrôlés dans
plusieurs manifestes ; il ne s'agit pas de 122 fichiers distincts.

[FAIT] Le corpus utilise des observations réelles NAB : 128 entrées train,
32 validation et 32 test, avec séparation par famille de métriques.
La supervision est l'interprétation du calcul d'un outil externe, sans
annotations humaines de causalité ni labels humains de détection d'anomalies.

[FAIT] Les journaux train indiquent deux époques, 16 étapes, 16 contrôles de
gradient et des poids d'adaptateur modifiés. La mémoire CUDA allouée maximale
est 4 589 704 704 octets sur Tesla T4. Le manifeste conserve les champs de
préparation `training_executed=false` et `status=prepared_not_submitted` :
ces champs sont périmés et contredisent les journaux d'exécution. Les fichiers
originaux restent conservés sans correction rétrospective.

| Mesure HF sur 32 exemples test | Base | Adaptateur |
| --- | ---: | ---: |
| Schéma valide | 4 | 31 |
| Acceptation garde-fou | 4 | 30 |
| Rejet garde-fou | 28 | 2 |
| Abstention du modèle | 0 | 0 |
| Décision exacte | 4 | 30 |
| Identifiants de preuves exactement attendus | 4 | 30 |

[INTERPRÉTATION] L'adaptateur améliore ces mesures sur ce corpus précis.
Cela ne démontre pas sa pertinence sémantique, son utilité sur des incidents
CI, ni sa capacité d'abstention. La comparaison n'évalue pas Ollama.

[FAIT] Cet adaptateur 4.03 n'est pas activé dans l'application. Une fusion
et une conversion GGUF distinctes restent nécessaires pour Ollama, puis
un contrôle local et un branchement propre à son contrat.

[INCONNU] Qualité des explications après revue humaine et comportement
après fusion bf16 et quantification Q4_K_M.

[FAIT] Statut conservé : prototype ; aucune qualification d'expert.
