# Phase 2 — Supervisor Agent : proposition isolée

[FAIT] Préparée le 20 octobre 2026 (Africa/Tunis). **Non appliquée au portail.**

- Phase 1 vérifiée : six empreintes, SQLite, 86 artefacts.
- Quatre rôles logiques et seize capacités existantes enregistrées.
- Investigation déterministe bornée, preuves contrôlées, demandes d'analyse explicitement autorisées.
- Interface minimale Django et assistance de priorité LLM facultative avec repli.
- **261 tests : 260 réussis, 1 ignoré.**
- **Trois fichiers existants proposés à modification ; deux modèles nouveaux et une migration non exécutée.**
- Portail réel et base inchangés ; anomalie 4.03 conservée.

Lire dans l'ordre : [audit](01-audit.md), [architecture](02-architecture.md), [registre](03-agent-registry.md), [contrats](04-supervisor-contracts.md), [parcours](05-workflow.md), [tests](06-tests.md), [fichiers/diff](07-diff.md), [décision](08-decision.md).

Diff complet : [integration-proposee.diff](integration-proposee.diff). Extrait de migration à valider séparément : [migration-proposee.diff](migration-proposee.diff). Les deux ne sont pas à appliquer cumulativement.

Preuves : `verification.json`, `phase1-gate.json`, `capability-audit.json`, `ollama-availability.json`, `all-tests.log`, `manifest-sha256.json`.

Validation attendue avant toute application. Prototype consultatif ; aucune exécution de remédiation.
