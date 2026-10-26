# Triage assist? par IA ? localisation Defects4J (11 octobre 2026)

Ce document est une aide de triage pr?par?e ? partir des entr?es, traces, sorties brutes et extraits candidats d?j? gel?s. Il n?effectue aucune nouvelle g?n?ration, ne lit pas les fichiers de patch et ne constitue pas une revue humaine. Les colonnes r?serv?es au reviewer restent vides dans le CSV de revue.

## Port?e et contr?les m?caniques

[FAIT] Les artefacts utilis?s sont les entr?es gel?es (`3dafe581?`), les g?n?rations gel?es (`cd32c96f?`) et le paquet de revue sans oracle (`3b89f2e4?`). Les empreintes compl?tes figurent dans `LOCALIZATION_24_POSTSCORE_SHA256_20261011.json`.

[FAIT] Sur 24 dossiers, le mod?le a renvoy? 6 r?ponses `candidate` et 18 `insufficient_evidence`. Le contr?le m?canique de provenance confirme que les 22 identifiants cit?s existent et sont li?s ? un fichier class?; chaque fichier class? a au moins un identifiant cit?. Cela ne prouve ni que la citation soutient l?explication, ni que le fichier est causal.

[FAIT] Une comparaison d?terministe des noms de fichiers pr?sents dans les frames de pile conserv?es avec les basenames des candidats trouve au moins un recoupement pour les abstentions suivantes : Compress-22 (`BZip2CompressorInputStream.java`), Compress-37 (`TarArchiveInputStream.java`), Jsoup-84 (`W3CDom.java`, `NodeTraversor.java`) et Jsoup-53 (`QueryParser.java`, `Selector.java`, `Element.java`). Les 14 autres abstentions sans recoupement exact sont : Compress-25, Compress-16, Compress-15, Compress-10, Jsoup-91, Jsoup-43, Jsoup-17, Time-22, Time-23, Time-15, Time-16, Time-25, Time-19 et Time-24. Ce test est lexical et n??value pas la pertinence de la frame.

## Dossiers `candidate` ? prioriser en revue humaine

| Dossier | Observation assist?e, sans verdict causal | Question de revue humaine |
|---|---|---|
| Compress-19 | [FAIT] Le classement est `Zip64ExtendedInformationExtraField`, puis `ZipFile`. [INTERPR?TATION] L?extrait du premier contient `reparseCentralDirectoryData`, nomm?e dans la trace; l?extrait de `ZipFile` montre l?appel de traitement Zip64. Les ?l?ments affich?s sont coh?rents avec l?explication de chemin d?ex?cution, sans d?montrer la cause du d?faut. | La preuve cit?e permet-elle de justifier le rang 1 et de distinguer le d?faut des autres fichiers de la cha?ne ? |
| Compress-13 | [FAIT] Le classement comporte quatre fichiers ZIP/archive. Le test porte sur `winzipBackSlashWorkaround`. [INTERPR?TATION] Les extraits fournis pour plusieurs fichiers class?s sont g?n?riques ou ne montrent pas directement la normalisation des s?parateurs; l?explication affirme un lien plus pr?cis que ce que ces extraits semblent montrer. | Les extraits soutiennent-ils le comportement de backslash attribu? aux fichiers class?s ? Le classement est-il trop large ? |
| Jsoup-85 | [FAIT] `Attribute.java` est premier et son extrait contient une validation `Validate.notEmpty(key)`; le test porte sur une cl? d?attribut non vide. [INTERPR?TATION] Le premier choix est directement coh?rent avec le sujet du test, mais les trois autres fichiers semblent moins ?tay?s par les extraits visibles. | La citation soutient-elle pr?cis?ment la r?gle test?e ? Les autres fichiers m?ritent-ils d??tre class?s ? |
| Jsoup-46 | [FAIT] Le test porte sur `testShiftJisRoundtrip`, tandis que les quatre extraits class?s concernent attributs/document/type de document. Le texte de sortie reconna?t l?absence de lien direct, tout en donnant le statut `candidate`. [INTERPR?TATION] Cette tension entre statut et explication m?rite examen; les ?l?ments fournis ne justifient pas clairement les fichiers choisis. | Le statut `candidate` respecte-t-il le seuil de preuve requis, ou fallait-il s?abstenir ? Les extraits sont-ils pertinents ? l?encodage Shift-JIS ? |
| Jsoup-67 | [FAIT] Le test porte sur `handlesDeepStack`; trois candidats sont parser/tree-builder et un est `QueryParser`. [INTERPR?TATION] Les extraits du parser et du tree builder ont une proximit? th?matique, alors que `QueryParser` semble ?loign? du parsing HTML montr?. La trace/extraits ne suffisent pas ici ? ?tablir la causalit?. | Les citations ?tayent-elles le rang relatif ? `QueryParser` est-il un distracteur non justifi? ? |
| Time-27 | [FAIT] La trace nomme `PeriodFormatter.java`; le classement place ce fichier au rang 4. Les premiers extraits sont des fabriques de p?riodes/formatters, tandis que l?extrait `PeriodFormatter` montre le chemin de parsing. [INTERPR?TATION] Le fichier cit? dans la trace para?t sous-class? par rapport aux extraits visibles; les ?l?ments ne d?montrent pas le d?faut causal. | Le rang de `PeriodFormatter.java` est-il d?fendable face ? la trace ? Les citations soutiennent-elles les trois premiers rangs ? |

## Abstentions ? examiner

[INTERPR?TATION] Les quatre abstentions avec basename de candidat ?galement pr?sent dans une frame (Compress-22, Compress-37, Jsoup-84, Jsoup-53) sont des cas utiles pour v?rifier si le mod?le a ?t? prudemment conservateur ou s?il a manqu? un signal exploitable. Une frame de pile seule n?est pas une preuve de cause; ne les ?tiqueter ni comme faux n?gatifs ni comme abstentions incorrectes sans revue du contenu.

[INTERPR?TATION] Pour les 14 abstentions sans recoupement lexical exact, le comportement peut ?tre prudent au regard des extraits disponibles. L?absence de correspondance de basename ne d?montre toutefois pas que les preuves sont insuffisantes : noms de m?thodes, wrappers, appels indirects et limites de troncature peuvent cacher des liens.

## Conclusions et limites

[FAIT] Aucune valeur de classement n?a ?t? d?montr?e par la r?gle gel?e de l??valuation. Ce triage ne change pas cette d?cision et ne calcule aucun nouveau score.

[INCONNU] Le soutien s?mantique r?el des citations, la pertinence des fichiers propos?s, la v?rit? causale, la justesse des abstentions et le comportement sur des incidents CI r?els restent ? ?tablir par une revue humaine et/ou un benchmark adapt?.

[FAIT] Les fichiers de revue d?taill?e sont `results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/diagnostic/LOCALIZATION_24_SEMANTIC_REVIEW_PACKET_20261011.csv` (traces et extraits visibles; d?cisions humaines vierges) et `.../LOCALIZATION_24_HUMAN_REVIEW_TEMPLATE_POSTSCORE_20261011.csv`. Ce rapport ne remplit pas ces d?cisions. Route toujours d?sactiv?e; statut du profil : prototype.
