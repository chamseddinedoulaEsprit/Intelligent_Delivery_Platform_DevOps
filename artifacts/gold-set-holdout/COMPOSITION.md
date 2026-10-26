# Composition du hold-out

- 24 logs collectés : flask 6, fastapi 4, aiohttp 11, poetry 3 (comptes vérifiés dans `annotations.csv`).
- Les chiffres « aiohttp 14, poetry 6 » de la consigne totaliseraient 30 ; ils ne correspondent pas aux 24 fichiers présents.
- 13 logs exclus faute de ligne d'erreur dans le log : contrôle d'étiquette aiohttp ×11 (« Backport label added », selon la relecture humaine) et agrégateur fastapi ×2.
- 11 logs annotés par CD ; les 13 autres conservent ligne, catégorie et annotateur vides.
- Doublons connus : flask `DeprecationWarning` ×3, fastapi Dependabot ×2, poetry `dependency_not_found` (même message de snapshot) ×2.
- Les résultats portent uniquement sur les 11 logs avec ligne décisive validée ; les exclusions doivent rester visibles dans l'interprétation.
