# Rapport de reconstruction v2 des 24 entr?es

Date : 2026-10-11 (Africa/Tunis). Reconstruction finale, tokenizer seulement.

[FAIT] Le seuil pr?alable est satisfait : 24/24 cas ont au moins trois fichiers candidats source distincts et un prompt complet ? 4 096 tokens. Les 24 entr?es ont donc ?t? fig?es ensemble. Aucun cas n?a ?t? retir?.

[FAIT] Aucune r?f?rence ni aucun patch n?a ?t? ouvert; BM25 n?a pas ?t? utilis?; aucun poids de mod?le n?a ?t? charg? et aucune ?valuation/g?n?ration n?a eu lieu.

[FAIT] L?addendum n?3 est ant?rieur ? la reconstruction et reste inchang?. C?est la derni?re tentative. Les plafonds et la proc?dure sont fix?s dans `LOCALIZATION_24_INPUT_CONSTRUCTION_PROTOCOL_ADDENDUM_3_20261011.md`.

## Plafonds appliqu?s

[FAIT] Consigne B inchang?e (363 tokens), au plus 4 candidats source pris dans l?ordre d?terministe pr?-m?lange puis m?lang?s avec la graine 20261010; extraits ?128 tokens chacun, fen?tre centr?e avec marqueur explicite; trace ?640 tokens, t?te et fin avec marqueur; identifiants de tests ?64 tokens, pr?fixe d?identifiants entiers et nombre omis signal?. Limite totale inchang?e : 4 096 tokens. Les cas qui d?passeraient restent dans la cohorte en non-?valuables; aucun prompt v2 ne d?passe le plafond.

## D?composition tokenis?e des prompts v1

[FAIT] Comptage du prompt rendu complet avec le tokenizer et le chat template ?pingl?s. Les colonnes sont : consigne B / trace / identifiants de tests / extraits candidats / reste / total. ? Tests ? d?signe seulement `context.failing_tests`; les cadres d?appel apparaissent dans trace.

| Cas | B | Trace | Tests | Extraits candidats | Reste | Total v1 |
|---|---:|---:|---:|---:|---:|---:|
| Compress-22 | 363 | 1227 | 24 | 2385 | 1407 | 5406 |
| Compress-25 | 363 | 978 | 18 | 2456 | 1372 | 5187 |
| Compress-16 | 363 | 912 | 20 | 2488 | 1313 | 5096 |
| Compress-15 | 363 | 813 | 18 | 2595 | 1347 | 5136 |
| Compress-19 | 363 | 944 | 21 | 2508 | 1362 | 5198 |
| Compress-13 | 363 | 1749 | 38 | 2512 | 1329 | 5991 |
| Compress-10 | 363 | 821 | 18 | 2509 | 1343 | 5054 |
| Compress-37 | 363 | 981 | 22 | 2477 | 1329 | 5172 |
| Jsoup-91 | 363 | 2840 | 38 | 832 | 649 | 4722 |
| Jsoup-85 | 363 | 700 | 10 | 2233 | 1234 | 4540 |
| Jsoup-84 | 363 | 1085 | 19 | 2416 | 1242 | 5125 |
| Jsoup-53 | 363 | 986 | 11 | 2197 | 1205 | 4762 |
| Jsoup-43 | 363 | 1834 | 27 | 2482 | 1225 | 5931 |
| Jsoup-46 | 363 | 924 | 12 | 2224 | 1212 | 4735 |
| Jsoup-67 | 363 | 913 | 10 | 2371 | 1248 | 4905 |
| Jsoup-17 | 363 | 924 | 11 | 2575 | 1249 | 5122 |
| Time-22 | 363 | 1641 | 28 | 2451 | 1218 | 5701 |
| Time-23 | 363 | 773 | 12 | 2453 | 1254 | 4855 |
| Time-27 | 363 | 799 | 18 | 2471 | 1255 | 4906 |
| Time-15 | 363 | 758 | 13 | 2603 | 1291 | 5028 |
| Time-16 | 363 | 6031 | 126 | 2495 | 1245 | 10260 |
| Time-25 | 363 | 2672 | 69 | 2453 | 1259 | 6816 |
| Time-19 | 363 | 826 | 15 | 2445 | 1232 | 4881 |
| Time-24 | 363 | 5843 | 155 | 2503 | 1244 | 10108 |

## Longueurs et candidats v2

[FAIT] Tous les 24 prompts sont ?4 096. Jsoup-91 a 3 fichiers source candidats; chacun des 23 autres cas en a 4. Tous sont ?valuables selon le seul seuil pr?alable de construction (cible non examin?e ? ce stade).

| Cas | Candidats source | Prompt v2 (tokens) | Composants tronqu?s explicitement | ?tat |
|---|---:|---:|---|---|
| Compress-22 | 4 | 2542 | candidate_excerpts, trace | eligible_length |
| Compress-25 | 4 | 2508 | candidate_excerpts, trace | eligible_length |
| Compress-16 | 4 | 2488 | candidate_excerpts, trace | eligible_length |
| Compress-15 | 4 | 2492 | candidate_excerpts, trace | eligible_length |
| Compress-19 | 4 | 2532 | candidate_excerpts, trace | eligible_length |
| Compress-13 | 4 | 2528 | candidate_excerpts, trace | eligible_length |
| Compress-10 | 4 | 2514 | candidate_excerpts, trace | eligible_length |
| Compress-37 | 4 | 2507 | candidate_excerpts, trace | eligible_length |
| Jsoup-91 | 3 | 2188 | candidate_excerpts, trace | eligible_length |
| Jsoup-85 | 4 | 2425 | candidate_excerpts, trace | eligible_length |
| Jsoup-84 | 4 | 2456 | candidate_excerpts, trace | eligible_length |
| Jsoup-53 | 4 | 2433 | candidate_excerpts, trace | eligible_length |
| Jsoup-43 | 4 | 2429 | candidate_excerpts, trace | eligible_length |
| Jsoup-46 | 4 | 2431 | candidate_excerpts, trace | eligible_length |
| Jsoup-67 | 4 | 2445 | candidate_excerpts, trace | eligible_length |
| Jsoup-17 | 4 | 2419 | candidate_excerpts, trace | eligible_length |
| Time-22 | 4 | 2430 | candidate_excerpts, trace | eligible_length |
| Time-23 | 4 | 2450 | candidate_excerpts, trace | eligible_length |
| Time-27 | 4 | 2454 | candidate_excerpts, trace | eligible_length |
| Time-15 | 4 | 2438 | candidate_excerpts, trace | eligible_length |
| Time-16 | 4 | 2491 | candidate_excerpts, test_evidence, trace | eligible_length |
| Time-25 | 4 | 2480 | candidate_excerpts, test_evidence, trace | eligible_length |
| Time-19 | 4 | 2441 | candidate_excerpts, trace | eligible_length |
| Time-24 | 4 | 2469 | candidate_excerpts, test_evidence, trace | eligible_length |

## Empreintes

| Artefact | SHA256 |
|---|---|
| Addendum n?3 | `d779853ee72138d4a63cff82c69fdb63874c2714900740de3ffdb4eb889d1c13` |
| Entr?es v1 conserv?es | `1e13f22d4e66ed65a5d811b156144f8483ba5bc4622ff098dad31560ec8f2147` |
| Manifeste v1 conserv? | `fde18e4686778b1e2ef3616bda1744025314b30f3047ccb6495d915d9fef7162` |
| Archive v1 conserv?e | `8a249cab47e60d8cee70b556496c6ae88f7f16c9dee4ec4604992c75d1d06283` |
| D?composition tokenis?e v1 | `178cdc9247a657235867d88e49ee6860883072ed9b8120a967bf82f5f9530396` |
| Entr?es v2 fig?es | `3dafe581e113476d971bb554236417ce4a9cf6dad0a62cefe1bebb370538235d` |
| Manifeste v2 | `45beb9dea0de6f25f11e104b63dc5484d617da1d707ebcecdbeabea9e6c6a74c` |
| Contr?le de construction v2 | `33959b3f21ebd04a9f2c07d7d3ff7219ea31f6d55ddc080361ac24975019233d` |
| Constructeur v2 | `47a5415161f8c17d85ed49724508d79c3a03ed6c00d823fdb97a0d1aa8743b19` |
| Notebook Kaggle v2 | `348784a3940c9a87c0a9a5d3c338a31092376f27e374ff4b4eb9c1759a9f9216` |

[FAIT] Le manifeste v2 r?f?rence ?galement le SHA256 des entr?es v2, le hash du prompt B, du chat template, de v1 et de l?addendum. La cohorte v1 reste intacte et son ?tat est ? tentative abandonn?e, aucune ?valuation ?.

[INCONNU] La pr?sence de la cible faible dans chaque pool n?a pas ?t? v?rifi?e, conform?ment ? la fermeture des r?f?rences. Aucune conclusion de classement n?est donc possible ici.

[FAIT] Les 24 cas sont fig?s et l?arr?t demand? est respect? : aucune ?valuation n?a ?t? lanc?e.
