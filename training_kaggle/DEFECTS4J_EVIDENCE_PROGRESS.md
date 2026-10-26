# Préparation du corpus Qwen : état vérifié

Snapshot defects4j-evidence-review-v1 : 4 reproductions complètes, 130 dossiers
encore sans metadata de fin. Les sorties des campagnes antérieures sont
conservées. Aucun reviewer ni label causal n'est fabriqué.

Chaque dossier exporté contient les références des traces locales et extraits
de code avec SHA256, le split figé et une référence de patch réservée à
l'évaluation. Les fichiers *-inputs.jsonl excluent les références et annotations.
La validation des licences et la comparaison des signatures d'erreur restent
à faire lors de la revue.

La baseline de localisation par ordre des frames trouve un candidat dans
1 des 4 dossiers seulement. Les trois autres nécessitent un enrichissement
indépendant du patch (couverture ou analyse des appels depuis le test).
Les métriques actuelles Top-1/Top-3/MRR sont 0,25 sur ce snapshot. Ce n'est pas
un résultat Qwen et ce n'est pas une mesure de justesse causale.

L'audit automatique est ajouté après le lot de reproductions pour les prochains
lancements du script. Le processus déjà lancé peut avoir déjà chargé l'ancien
script ; si l'export final manque, exécuter audit_defects4j_evidence manuellement
dans un nouveau dossier après la fin. Ne pas relancer une campagne active
uniquement pour charger cette modification.

Le fine-tuning Public-Reviewed et E0/E1/E2 sur ce benchmark ne sont pas lancés.
Préconditions : finir et figer les preuves, établir la politique d'abstention,
vérifier les annotations et licences, puis adapter explicitement le nouveau
contrat au formateur SFT. Le corpus actuel n'a aucun exemple humain approuvé.
