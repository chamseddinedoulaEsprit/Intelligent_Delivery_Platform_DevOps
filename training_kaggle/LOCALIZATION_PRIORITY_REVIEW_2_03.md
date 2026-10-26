# Revue prioritaire du profil 2.03

Ce document extrait 16 dossiers des 74 conversations train : les 13 anciennes réponses devenues invalides et trois traces ambiguës. Aucun avis humain ni approbation n’est déduit de cette liste.

| Dossier | Motif de priorité | Proposition actuelle | Preuves citées | Décision requise |
| --- | --- | --- | --- | --- |
| Cli-7 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/java/org/apache/commons/cli2/builder/PatternBuilder.java | local-trace-7a0e635e8383f9fa, code-7821b6d2b913aecf-73 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Collections-1 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/java/org/apache/commons/collections/map/Flat3Map.java | local-trace-bb50245e4d3d9bd2, code-9f11b42fe08b3cc2-127 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Collections-4 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/java/org/apache/commons/collections/map/MultiValueMap.java | local-trace-8acbdcabdd3819bf, code-2c16301c173e289d-204 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Collections-7 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/java/org/apache/commons/collections/ExtendedProperties.java | local-trace-5445763f58cd4acd, code-2f574957d4449a6e-845 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Collections-8 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/java/org/apache/commons/collections/buffer/UnboundedFifoBuffer.java | local-trace-ce149b686becbc76, code-136668338a533568-147 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Gson-4 | Ancienne réponse invalide : unknown_or_duplicate_files, unknown_or_duplicate_evidence | gson/src/main/java/com/google/gson/stream/JsonReader.java | local-trace-0cc115346077a2bd, code-57e35b8661c4c95d-1573 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Gson-5 | Ancienne réponse invalide : unknown_or_duplicate_files, unknown_or_duplicate_evidence | gson/src/main/java/com/google/gson/DefaultDateTypeAdapter.java | local-trace-0ed7e968fca6a16c, code-e29f0591c086dcab-107 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Gson-7 | Ancienne réponse invalide : unknown_or_duplicate_evidence | gson/src/main/java/com/google/gson/stream/JsonReader.java | local-trace-039433363decf36a, code-64d15ca86b39debc-966 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| JacksonCore-1 | Message officiel/local divergent | src/main/java/com/fasterxml/jackson/core/JsonParser.java | local-trace-f537a07bdec68845, code-4808263028bbaa06-1001 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité ; vérifier la divergence de trace |
| JacksonCore-5 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/main/java/com/fasterxml/jackson/core/JsonPointer.java | local-trace-4bd21cfcedf4f95c, code-9c8ee0ca0453ab7d-204 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| JacksonXml-3 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/main/java/com/fasterxml/jackson/dataformat/xml/deser/FromXmlParser.java | local-trace-8509ec6d8cc69f5a, code-2ebe087c6ce6d593-601 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Lang-8 | Message officiel/local divergent | src/main/java/org/apache/commons/lang3/time/FastDateFormat.java | local-trace-55f8c14b75f90b58, code-14bc835da758f7f3-105 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité ; vérifier la divergence de trace |
| Math-2 | Message officiel/local divergent | abstention | aucune | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité ; vérifier la divergence de trace |
| Math-4 | Ancienne réponse invalide : unknown_or_duplicate_files, unknown_or_duplicate_evidence | src/main/java/org/apache/commons/math3/geometry/euclidean/threed/Line.java | local-trace-aefa0c365fba6ff7, code-c89b23b07417c833-114 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Math-6 | Ancienne réponse invalide : unknown_or_duplicate_files, unknown_or_duplicate_evidence | src/main/java/org/apache/commons/math3/optim/nonlinear/scalar/gradient/NonLinearConjugateGradientOptimizer.java | local-trace-52dd06b6a0565c7a, code-e4dca8c36ab82a52-184 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |
| Math-7 | Ancienne réponse invalide : unknown_or_duplicate_evidence | src/main/java/org/apache/commons/math3/ode/AbstractIntegrator.java | local-trace-44a8f456539dac84, code-be236833705769f7-323 | Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité |

## Trois reproductions ciblées

### JacksonCore-1

- Officiel : `junit.framework.AssertionFailedError: Expected an exception with one of substrings ([can not be represented as BigDecimal]): got one with message "null"`
- Local précédent : `junit.framework.AssertionFailedError: Expected an exception with one of substrings ([can not be represented as BigDecimal]): got one with message "Character N is neither a decimal digit number, decimal point, nor "e" notation exponential mark."`
- Local ciblé : `junit.framework.AssertionFailedError: Expected an exception with one of substrings ([can not be represented as BigDecimal]): got one with message "Character N is neither a decimal digit number, decimal point, nor "e" notation exponential mark."`
- Reproduction : `reproduced`. Équivalence sémantique et causale : non vérifiées.

### Lang-8

- Officiel : `junit.framework.AssertionFailedError: expected:<2:43PM [IC]T> but was:<2:43PM [PS]T>; junit.framework.AssertionFailedError: expected:<2:43PM [IC]T> but was:<2:43PM [PS]T>`
- Local précédent : `junit.framework.AssertionFailedError: expected:<10:42AM [IC]T> but was:<10:42AM [PS]T>; junit.framework.AssertionFailedError: expected:<10:42AM [IC]T> but was:<10:42AM [PS]T>`
- Local ciblé : `junit.framework.AssertionFailedError: expected:<6:01PM [IC]T> but was:<6:01PM [PS]T>`
- Reproduction : `reproduced`. Équivalence sémantique et causale : non vérifiées.

### Math-2

- Officiel : `junit.framework.AssertionFailedError: sample=-50`
- Local précédent : `junit.framework.AssertionFailedError: sample=-49`
- Local ciblé : `junit.framework.AssertionFailedError: sample=-49`
- Reproduction : `reproduced`. Équivalence sémantique et causale : non vérifiées.

## Comment rendre la décision

Ouvrir `datasets/localization-answer-review-v2/review.html` et rechercher l’ID du dossier. Lire l’entrée sélectionnée et les extraits de preuve, puis comparer à la proposition ; le fichier corrigé historique reste une référence faible et n’est pas une preuve causale. Pour les trois écarts, consulter aussi `datasets/localization-targeted-reproduction-v1/targeted_message_review.json` et les traces. Reporter la décision uniquement dans une copie de `datasets/localization-answer-review-v2/review_decisions_template.json`. Les autres dossiers resteront `pending`. Aucune approbation ne doit être portée par le générateur.
