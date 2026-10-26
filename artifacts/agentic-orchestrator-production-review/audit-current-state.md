# État vérifié

Le code du prototype possède déjà `PipelineRun`, `JobRun`, `Artifact`,
`WorkflowEvent`, `AnalysisRun`, `Investigation` et `InvestigationStep`.
`supervisor/services.py` impose un budget de 10 étapes, 15 appels et 120
secondes. Un GET affiche les résultats sans soumission. Une demande d'analyse
utilise un POST explicite et l'autorisation du backend 8005. Le registre
fermé associe quatre rôles à seize analyseurs. Ollama donne un conseil de
priorité facultatif et le fallback est déterministe.

Le connecteur GitHub Actions lit l'API par GET, limite les URL, redirections,
pages, appels et tailles, et refuse l'exécution du code importé. La table
`CIImport` possède une unicité `(connection, remote_run_id, remote_attempt)`.
Le reçu distingue `http_403` de `report_absent_or_ambiguous`. La provenance
des artefacts est vérifiée par contrat et SHA-256.

Le Supervisor précédent acceptait un résultat marqué `usable` après les
contrôles du backend, mais sa synthèse ne présentait pas un bilan séparé des
citations et de la fraîcheur des preuves. La nouvelle porte de contrôle
réévalue ces éléments. Sa portée reste structurelle : la vérité sémantique
d'une explication n'est pas attestée.

Le portail principal possède un `supervisor/services.py` dont l'empreinte
SHA-256 est `1ACABC0EE87E38F91C96957D0FE7218A9D4F41B84603796DCEACCEFA3E842F1B`.
Le fichier source de la démonstration a
`20F4DA8D01A4947ED79134E8384E2AD660307B8E253D501EAEBB9E5341A51DCC`.
Une intégration ultérieure exige donc une revue de compatibilité distincte.
