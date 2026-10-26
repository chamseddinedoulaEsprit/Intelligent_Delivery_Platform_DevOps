# Proposition de phase 1 — Evidence & Artifact

**Non appliquée.** Portail et base applicative inchangés. Dossier de revue du 19 octobre 2026.

1. [Audit technique](01-audit-technique.md)
2. [Inventaire et compatibilité](02-inventaire-compatibilite.md) — [inventaire détaillé](02-inventory.json), [simulation d'admissibilité](02-compatibility.json)
3. [Contrats versionnés](03-contrats-versionnes.md) — [catalogue](03-schema-catalogue.json), [exemple explicitement synthétique](03-exemple-synthetique.json)
4. [Architecture et stratégie de retour arrière](04-architecture.md)
5. [Matrice des 16 analyseurs](05-matrice-analyseurs.md)
6. [Tests et limites](06-tests-preuves.md) — [journal complet](tests.log), [vérification](verification.json)
7. [Fichiers et impact](07-diff-et-impact.md) — [diff complet](integration-proposee.diff)
8. [Décision et commandes de reproduction](08-decision-et-reproduction.md)

## Résultat vérifié

- 86 artefacts, 86 hashes valides, tous marqués MEASURED_SIMULATION, tous sans version de schéma.
- 7 anciens rapports PIPELINE_HISTORY présentent un run hors de l'intervalle déclaré.
- 62 artefacts restent admissibles par compatibilité contrôlée ; 24 restent consultables mais sont bloqués pour analyse.
- 10 analyses READY seraient bloquées au prochain refresh : deux 2.02, deux 4.03 et six 4.04. Aucune de ces lignes n'a été modifiée.
- Suite finale : 210 tests, 209 réussites et 1 ignoré (symlink Windows), 197,948 secondes. Les 40 tests ajoutés complètent les 170 historiques ; une fixture historique ACTION_PROPOSAL a été adaptée au contrat, sans supprimer l'assertion testée.
- `makemigrations --check --dry-run` : No changes detected. Contrôles Django : aucun problème.
- 639 empreintes de fichiers protégés, dont la base SQLite, comparées avant/après : aucune différence ; aucun nouveau fichier dans le périmètre protégé.

## Limites à accepter avant application

La proposition vérifie format, contexte, cohérence et intégrité. Un import utilisateur reste une déclaration non attestée indépendamment. Le connecteur 3.06 reste indisponible. La disponibilité des modèles n'est pas sondée. Aucun superviseur ni nouvel agent n'est créé.

Les premiers essais ont détecté puis permis de corriger une classification de dépassement de taille et une fixture de proposition devenue insuffisante. `tests.log` et `verification.json` sont la validation finale ; le journal ciblé initial est conservé avec le suffixe `initial`.

Le diff comporte trois fichiers existants modifiés et trois nouveaux. Les copies de contexte sous `proposed/` ne sont pas toutes des changements. Les scripts de revue ne sont pas des scripts d'application et ne font pas partie du patch.

**Décision attendue : validation explicite du diff et de l'impact legacy. Aucun changement n'est appliqué tant que cette décision n'est pas reçue.**
