# Profil 4.04 : correction de contrat v2 — 13 octobre 2026

[FAIT] La v1 est conservée. Sur 57 exemples test, la base a 0/57 réponses
acceptées et l'adaptateur 6/57. Les 108 rejets ont `next_check: null` alors
que le schéma impose une chaîne. Les 114 générations se terminent par `eos` ;
une limite de sortie atteinte n'explique pas ces rejets.

[FAIT] Le [protocole de correction](PROFILE404_CONTRACT_V2_PROTOCOL_20261013.md)
a le SHA256 `96855db3eaceda743c07c2ee7b1a25f7d3059167c125932b6ce2b88e4a11a4b8`.
Le corpus v2 est dans `datasets/profile404-contract-v2-20261013/` et possède
son propre `SHA256.json`. Seul le message système change ; les 30/60/57
cibles, les sources publiques et les partitions restent inchangées. Le
rejeu des 147 exemples à partir de leurs sources et les 18 empreintes du
corpus passent. Les 147 prompts sont sous le budget : maximum 648 tokens,
plus 512 réservés à la génération, pour une limite de 2 048.

[FAIT] Le notebook privé v2, 58 112 octets, a le SHA256
`6c7d0bce500365d3681609768245b01138b07927acfd629a05216915aeae3d82`.
Il réutilise le bundle source Kaggle de SHA256
`d1a1ab890ad40b9697da4639a7ef1f729eb8ef4b2a684e3faa8b6e04c557fb68`
et remplace uniquement les exemples et la configuration vérifiés. Le test
local du paquet passe sans charger de modèle.

[FAIT] La version 1 du kernel privé
`chamsdl/idp-profile-4-04-contract-v2` a été soumise le 13 octobre 2026.
Au dernier contrôle, son état est `QUEUED`. Le collecteur
`collect_profile404_contract_v2.py` tourne et ne fera que télécharger et
vérifier les résultats après `COMPLETE`. Il n'installe aucun modèle et
n'active aucun profil dans l'application.

[INTERPRÉTATION] La v2 est une expérience de conformité du format. Les 57
cas test ayant été consultés pour diagnostiquer la v1, tout nouveau score sur
eux sera diagnostique et ne prouvera pas une amélioration indépendante.

[INCONNU] Aucun résultat du kernel v2, aucune mesure locale Ollama et aucune
validation sémantique humaine ne sont encore disponibles. Le statut 4.04
reste **prototype** ; aucune expertise n'est revendiquée.
