# Addendum n?3 - derni?re tentative de reconstruction v2

Date: 2026-10-11 (Africa/Tunis). Cet addendum compl?te le protocole de construction initial et l addendum n?2 sans modifier leurs textes gel?s. Il s applique uniquement ? la derni?re tentative de reconstruction des entrees v2. Option B reste une campagne d evaluation unique sur les 24 cas; aucune campagne de confirmation distincte n est pr?vue.

## Mesure v1 avant reconstruction

[FAIT] D?composition ex?cut?e sur les entrees v1 gel?es avec Qwen/Qwen3-4B-Instruct-2507, r?vision cdbee75f17c01a7cc42f958dc650907174af0554 et le chat template dont SHA256 est 64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326. Les totaux reconstruits par le tokenizer correspondent exactement aux 24 longueurs du manifeste v1. Aucun poids de mod?le ni r?f?rence n a ?t? charg? ou ouvert.

[FAIT] Les composants sont attribu?s dans le prompt complet par offsets tokenizer. Un token enti?rement dans un segment est attribu? ? ce composant; les tokens de fronti?re, marqueurs de chat, champs et structure JSON restants sont dans ? reste ?. Les colonnes s additionnent au total exact. ? preuves de tests ? d?signe ici uniquement les identifiants `context.failing_tests`; la trace et ses cadres de tests sont compt?s sous ? trace ?. V1 ne contient pas le code source des fichiers de test comme preuve.

| [FAIT] Cas | Consigne B | Trace | Identifiants de tests | Extraits source candidats | Reste | Total prompt |
|---|---:|---:|---:|---:|---:|---:|
| [FAIT] Compress-22 | 363 | 1227 | 24 | 2385 | 1407 | 5406 |
| [FAIT] Compress-25 | 363 | 978 | 18 | 2456 | 1372 | 5187 |
| [FAIT] Compress-16 | 363 | 912 | 20 | 2488 | 1313 | 5096 |
| [FAIT] Compress-15 | 363 | 813 | 18 | 2595 | 1347 | 5136 |
| [FAIT] Compress-19 | 363 | 944 | 21 | 2508 | 1362 | 5198 |
| [FAIT] Compress-13 | 363 | 1749 | 38 | 2512 | 1329 | 5991 |
| [FAIT] Compress-10 | 363 | 821 | 18 | 2509 | 1343 | 5054 |
| [FAIT] Compress-37 | 363 | 981 | 22 | 2477 | 1329 | 5172 |
| [FAIT] Jsoup-91 | 363 | 2840 | 38 | 832 | 649 | 4722 |
| [FAIT] Jsoup-85 | 363 | 700 | 10 | 2233 | 1234 | 4540 |
| [FAIT] Jsoup-84 | 363 | 1085 | 19 | 2416 | 1242 | 5125 |
| [FAIT] Jsoup-53 | 363 | 986 | 11 | 2197 | 1205 | 4762 |
| [FAIT] Jsoup-43 | 363 | 1834 | 27 | 2482 | 1225 | 5931 |
| [FAIT] Jsoup-46 | 363 | 924 | 12 | 2224 | 1212 | 4735 |
| [FAIT] Jsoup-67 | 363 | 913 | 10 | 2371 | 1248 | 4905 |
| [FAIT] Jsoup-17 | 363 | 924 | 11 | 2575 | 1249 | 5122 |
| [FAIT] Time-22 | 363 | 1641 | 28 | 2451 | 1218 | 5701 |
| [FAIT] Time-23 | 363 | 773 | 12 | 2453 | 1254 | 4855 |
| [FAIT] Time-27 | 363 | 799 | 18 | 2471 | 1255 | 4906 |
| [FAIT] Time-15 | 363 | 758 | 13 | 2603 | 1291 | 5028 |
| [FAIT] Time-16 | 363 | 6031 | 126 | 2495 | 1245 | 10260 |
| [FAIT] Time-25 | 363 | 2672 | 69 | 2453 | 1259 | 6816 |
| [FAIT] Time-19 | 363 | 826 | 15 | 2445 | 1232 | 4881 |
| [FAIT] Time-24 | 363 | 5843 | 155 | 2503 | 1244 | 10108 |

## Plafonds fixes de v2

[FAIT] Les plafonds suivants sont fix?s maintenant ? partir des longueurs v1 ci-dessus uniquement; aucune cible, patch, r?f?rence ou score n a ?t? consult? :

- au plus 4 candidats source; conserver les quatre premiers de l ordre d?terministe pr?-m?lange d?j? fig?, puis m?langer les candidats conserv?s avec la graine 20261010;
- au plus 128 tokens de composant par extrait candidat; si n?cessaire, garder une fen?tre centr?e d?terministe autour du centre de l extrait v1, avec le marqueur visible `[SOURCE EXCERPT TRUNCATED AROUND CENTER]`;
- au plus 640 tokens de composant pour la trace; si n?cessaire, garder t?te et fin avec le marqueur visible `[TRACE MIDDLE OMITTED BY 640-TOKEN CAP]`;
- au plus 64 tokens pour la liste JSON des identifiants de tests; conserver les identifiants entiers dans leur ordre initial tant qu ils tiennent, et indiquer explicitement le nombre omis dans le contexte.

[FAIT] Chaque prompt utilisateur contiendra un avis fixe d?crivant les quatre plafonds et les coupes; les composants coup?s seront signal?s par cas. La consigne syst?me B et son SHA256 119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8 restent inchang?s. Les coupes sont d?terministes et visibles, jamais silencieuses. Aucun autre candidat n est ajout?; les tests ne sont jamais des candidats.

[INTERPR?TATION] Le pire total v1 se d?compose en 363 tokens B, 6031 trace, 155 identifiants de tests, 2503 extraits et 1244 reste. Les plafonds propos?s laissent une marge sous 4096 m?me en prenant le plus grand reste v1, avant r?duction du nombre de candidats; une v?rification exacte par prompt sera faite avant tout gel v2. Ce calcul de marge ne remplace pas le comptage final.

## Seuil, gel et arr?t

[FAIT] La limite reste 4096 tokens. Apr?s application des coupes, mesurer chaque prompt complet avec le m?me tokenizer et le m?me template. Si moins de 12 cas sur 24 ont ? la fois un prompt <=4096 et au moins trois fichiers source candidats, ne pas figer v2; annoncer le r?sultat et arr?ter sans relever la limite. Si 12 ou plus satisfont ces conditions, figer les 24 lignes ensemble avec SHA256; les cas d?passant 4096 restent dans la cohorte, marqu?s non ?valuables, sans troncature suppl?mentaire.

[FAIT] La r?gle de s?lection des candidats reste celle d?j? gel?e; seul le plafond autoris? de quatre limite le pr?fixe de cet ordre. La graine reste 20261010. La r?gle de d?cision, les param?tres de g?n?ration, le mod?le, la r?vision, la consigne B et la limite ne changent pas. Aucun run de mod?le, benchmark ni ouverture de r?f?rence n est autoris? par cet addendum.

[FAIT] Ceci est la derni?re tentative de reconstruction. Si le seuil de 12 cas n est pas atteint, la conclusion consign?e sera exactement : ? benchmark de classement non construit dans le budget ?. Les 24 cas restent dans la cohorte; aucun n est retir? ni remplac?.

[FAIT] Limites conserv?es : contamination possible de Defects4J dans le pr?-entra?nement de Qwen; pool majoritairement issu du m?me paquet, potentiellement plus facile et moins proche d un incident CI r?el; BM25 n a pas ?t? utilis? pour construire le pool et ne serait pas une baseline ind?pendante s il ?tait calcul? sur ce pool partag?; le bootstrap par cas ignore la corr?lation intra-projet et peut ?tre optimiste.

## Empreintes des sources de mesure

- SHA256 des entrees v1: `1e13f22d4e66ed65a5d811b156144f8483ba5bc4622ff098dad31560ec8f2147`
- SHA256 du manifeste v1: `fde18e4686778b1e2ef3616bda1744025314b30f3047ccb6495d915d9fef7162`
- SHA256 du tableau de d?composition v1: `178cdc9247a657235867d88e49ee6860883072ed9b8120a967bf82f5f9530396`
- SHA256 de la consigne B: `119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8`
- SHA256 du protocole de construction initial: `c77178c3d38a36c11fee0d4250d2068c36db2d8bc27fd50eb7d474efbbc285ac`
- SHA256 de l addendum n?2: `523917d044b23eda0353014e7f5fa0e9b9c43945ca5051dbeaab172f765f50d6`
- SHA256 de la pr?sente mesure reproduite avant reconstruction: ? calculer et enregistrer s?par?ment apr?s sauvegarde de ce texte.
