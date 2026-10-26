# 04 — Architecture proposée

[INTERPRÉTATION] Extension des services existants, sans second backend ni nouveau superviseur.

```mermaid
flowchart TD
    U[Utilisateur Django] --> O[owned_pipeline]
    C[Collecteur local autorisé] --> P[put et enveloppe v1]
    O --> I[Import JSON et contrôle du contexte]
    I --> P
    P --> H[JSON canonique et SHA256]
    H --> A[Artifact immuable ORM]
    A --> E[WorkflowEvent idempotent]
    E --> D[assess : schéma, contexte, provenance, temps]
    D --> R[AnalysisRun : READY ou WAITING_DATA]
    D --> Q[capabilities : rapport structuré en lecture seule]
    R --> X[Demande explicite avec autorisation 8005]
    X --> B[Backend existant]
    A --> L[Consultation historique conservée]
```

## Stockage sans migration

Artifact.payload._evidence contient la version et le contexte, sous hash. Les colonnes existantes restent l'autorité de rattachement. AnalysisRun.input_snapshot._evidence_report conserve reasons/artifacts ; missing reste une liste de messages français pour le template existant. Aucune nouvelle valeur de statut.

La métadonnée _evidence_report est retirée des entrées BackendRun avant soumission. Le jeton et son contexte d'autorisation ne sont jamais placés dans ces données. Identité Django, TTL et refus backend restent inchangés.

## Interfaces déterministes pour le futur registre

`inspect_evidence(user, run_id, artifact_id, analyzer=None, expected_job_id=None)` : 404 pour ressource étrangère ; résultat avec admissible, reasons[], warnings[], origine conservée et schema_version.

`capabilities(user, run_id)` : analyses pertinentes, état stocké, preuves et raisons structurées, moteur configuré et observé. `engine_availability=unverified_without_authorized_backend_request` : aucune disponibilité inventée et aucun appel réseau. Pas de champ brut de log, pas de secret, pas d'action d'exécution.

`assess(event, spec)` : helper interne après contrôle d'accès. Même entrée et même temps d'évaluation donnent la même décision ; une expiration peut modifier l'admissibilité à un instant ultérieur.

Les analyses déjà soumises sont figées, le rapport calculé en lecture seule peut indiquer un blocage actuel sans changer leur état historique. Un ancien résultat reste historique, pas une nouvelle validation.

## Migration, activation et retour arrière proposés

Aucune migration de schéma ou de données. Tous les 86 artefacts restent inchangés. L'activation future nécessitera validation du diff, sauvegarde SQLite par API, vérification des hashes, tests appliqués, puis démarrage contrôlé. Ce document n'autorise ni n'exécute ces actions.

Rollback de code : restaurer les trois fichiers existants depuis une sauvegarde prise au moment de l'application et retirer les trois ajouts. Pas de suppression de lignes ; les payloads v1 restent lisibles avec les champs métier au même niveau. L'ancien code ignore les métadonnées ; il n'applique plus leurs contrôles. Pour cette raison suspendre les nouvelles soumissions pendant un rollback, garder la base et les preuves, et décider séparément de toute restauration complète. Une sauvegarde antérieure restaurée ferait perdre des écritures ultérieures : jamais automatiquement.
