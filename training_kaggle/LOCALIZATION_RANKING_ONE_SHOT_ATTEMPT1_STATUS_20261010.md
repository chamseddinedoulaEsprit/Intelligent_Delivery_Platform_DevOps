# Tentative Kaggle one-shot — arrêt de précontrôle, 2026-10-10

## État vérifié

- Noyau : `chamsdl/idp-qwen-localization-ranking-test-v1`, version 1, état
  Kaggle `ERROR`.
- L’évaluateur s’est arrêté en phase `preflight` sur `Compress-1` : prompt B
  de **4 725 tokens**, au-delà de la limite gelée de **4 096**. La troncature a
  été refusée comme prévu.
- `rows_generated=0`. Aucun poids du modèle n’a été chargé, aucune génération
  n’a eu lieu et aucune référence de patch n’a été ouverte. Aucun score n’est
  disponible.
- L’archive `/kaggle/working/localization-ranking-one-shot-20261010T181318Z.zip`
  a été récupérée. Son SHA256 est
  `e637c2c51455538499d18c7036e0bc97a8f4e198af13f55dfec39c62a7eb5930`.
  Le dossier local correspondant est
  `results/localization-ranking-one-shot-kaggle-attempt1/`.

## Décision de protocole

Ce résultat est un arrêt de garde avant génération, pas un score nul du modèle.
La seule manière de poursuivre serait de changer la limite de prompt figée ou
le contenu visible. Les conditions de la phase 2 n’autorisent une correction et
une relance qu’en cas d’échec technique de données, dtype ou appareil; cette
limite préenregistrée n’entre pas dans ces cas. Le test one-shot ne doit donc
pas être relancé sous une configuration modifiée. Une nouvelle évaluation
nécessite un nouveau jeu de test ou une autorisation de protocole distincte.

Ce rapport ne modifie ni le préenregistrement, ni l’addendum n°1, ni
l’addendum n°2, ni les entrées gelées.
