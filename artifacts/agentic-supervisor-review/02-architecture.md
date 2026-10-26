# Architecture proposée

[INTERPRÉTATION] Le planificateur déterministe est le socle. Les quatre agents sont des rôles du registre, pas des services ou modèles supplémentaires.

```mermaid
flowchart TD
    U[Utilisateur Django] --> P[Pipeline autorisé]
    P --> S[Supervisor : objectif fermé et budget]
    S --> E[capabilities + inspect_evidence + assess]
    E --> R[Registre des 16 capacités / 4 rôles]
    R --> I[Investigation + étapes persistées]
    I --> H[Historique existant autorisé]
    I --> A[POST explicite de demande d'analyse]
    A --> D[submit_analysis existant]
    D --> C[Contexte exact de la session]
    C --> W[Worker console existant]
    W --> B[POST 8005 : autorité réelle]
    B --> M[Moteurs existants]
    H --> V[Vérification du résultat et des preuves]
    V --> F[Synthèse consultative et action humaine]
```

Les GET ne créent aucune investigation, analyse, demande ni synchronisation. Un POST prépare un plan sans lancer d'analyse. Un autre POST, par étape, autorise explicitement la demande au mécanisme existant. Le bouton d'actualisation est lui aussi un POST : il ne soumet jamais de nouvelle analyse.

L'historique des analyses de ce pipeline fait office de mémoire. Aucune base vectorielle et aucun accès implicite aux projets d'autres utilisateurs.

Une contradiction observable entre l'état du pipeline et des jobs échoués est signalée. Une divergence AnalysisRun/backend est signalée sans correction. Les hypothèses contradictoires ne sont pas arbitrées comme des faits : leur vérité causale n'est pas établie par un contrôle JSON.

## Compatibilité

Les trois seuls fichiers applicatifs existants proposés à modification sont `portal/settings.py`, `portal/urls.py` et `delivery/templates/delivery/pipeline.html`. Ils ajoutent respectivement l'application, ses routes et un lien de navigation. Tout le reste est nouveau sous `supervisor/`.

L'installation nécessite une validation séparée de la nouvelle migration. Le portail actuel reste exploitable tant que cette proposition n'est pas appliquée. Les 24 artefacts historiques non admissibles ne deviennent pas admissibles à travers le superviseur.
