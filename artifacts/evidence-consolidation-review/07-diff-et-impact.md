# 07 — Diff proposé, non appliqué

Le diff complet est integration-proposee.diff. La copie proposée contient les sources de contexte inchangées, mais seuls les fichiers listés ici appartiennent au patch.

| Fichier | Opération | SHA256 proposé |
| --- | --- | --- |
| devops_portal/delivery/evidence_contracts.py | ajouter | 99d53a85dc919fd9cdaef23d4494593e37fd7eaec6f9f10cf98b321c956bb169 |
| devops_portal/delivery/services/dispatch.py | modifier | a299fcc5bc8f105fce08e969b07ffa03f5ca0e2b2fd8f5a45f96def20c37dc11 |
| devops_portal/delivery/services/evidence.py | modifier | 0f9b18ef5e7a28637434e9e4d58c2be27842e480a72d8a48ab01d80cf20d11fc |
| devops_portal/delivery/services/provenance.py | ajouter | 963c3a180ef46a8f0e2bac7a3100a96e1b3ddac4b0a45575770e0d339de237cc |
| devops_portal/delivery/test_evidence_contracts.py | ajouter | c19860b712b805daad353cea7edb3b97dddce3bbb7b8149e4d618c5e4a22d78b |
| devops_portal/delivery/tests.py | modifier | 5686c523176d7d117fb5b6c46e5b7c3950849ffb307f31df936c7bbc4b89f21c |


Justifications : evidence.py ajoute l'enveloppe aux nouvelles mesures et vérifie les imports v1 ; dispatch.py expose assess/capabilities et stocke les motifs structurés sans nouveau statut ; tests.py adapte uniquement la fixture de proposition ; evidence_contracts.py décrit et valide les schémas ; provenance.py contrôle les références et compatibilité ; test_evidence_contracts.py couvre ces comportements.

Aucun modèle, migration, formulaire, vue, template, réglage de production, authentification, moteur, runner ou serveur 8005 modifié. Trois fichiers existants et trois ajouts attendus. Les outils de revue à la racine de ce dossier et review_settings.py ne font pas partie du diff d'application.

Comportements volontairement plus stricts : imports legacy non documentés bloqués pour analyse ; job/attempt précis ; historiques sourcés ; pas de fallback vers une ancienne preuve valide après une preuve invalide ; 10 READY historiques bloqués après revalidation. Les analyses soumises et leurs résultats restent figés. La conservation d'un artefact n'implique pas son admissibilité.

Migration : aucune. Les nouveaux types réservés ne sont PAS ajoutés à ARTIFACT_TYPES. Une activation ultérieure nécessitera sa propre justification de migration. Ne pas lancer build_proposal.py sur une copie déjà modifiée : les gardes d'édition exacte refuseront la répétition.
