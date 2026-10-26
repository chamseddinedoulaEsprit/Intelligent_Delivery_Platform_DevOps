# Profil 4.04 — révision du contrat de sortie, 13 octobre 2026

[FAIT] Le run v1 est conservé. Sur ses 57 cas test publics, la base a 0/57
sorties acceptées et l'adaptateur 6/57. Les 108 rejets observés entre les
deux variantes ont `next_check: null` ; le garde-fou exige une chaîne non vide.
Ces sorties terminent naturellement, sans preuve de troncature.

[FAIT] La révision v2 modifie uniquement le message système pour imposer les
six champs JSON exacts et la valeur textuelle non vide de `next_check` déjà
présente dans les cibles. Les données sources publiques, les fenêtres de cinq
runs, les partitions par dépôt, les résultats de l'outil, les cibles,
le garde-fou, le modèle de base et les paramètres QLoRA restent inchangés.
Les fichiers v1 ne sont pas écrasés.

[INTERPRÉTATION] Cette correction traite un défaut de format. Elle ne peut
établir un gain métier ni une qualité sémantique des explications.

[FAIT] Les 57 cas test ont déjà été observés dans le diagnostic v1. Toute
nouvelle mesure sur ces mêmes cas doit porter la mention « diagnostic de
contrat après observation du test » ; elle ne constitue pas une évaluation
indépendante et ne justifie pas à elle seule l'activation du modèle.

[INCONNU] La conformité de la v2, son coût mémoire local et sa qualité sur des
incidents CI non observés ne sont pas établis à la date de ce protocole.
