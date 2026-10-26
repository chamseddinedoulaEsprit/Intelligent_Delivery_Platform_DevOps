# Proposition d'intégration — non appliquée — 13 octobre 2026

[FAIT] Fine-tuning arrêté par décision utilisateur, seuil 100 conservé, 63 train utilisables. Le cas 2 de validation n'est pas réécrit comme cas 3. Aucun verdict sur un adaptateur inexistant. L'application n'est pas modifiée, aucun modèle activé. Les profils protégés ne sont pas touchés.

[INTERPRÉTATION] Proposition : service d'extraction **TF-IDF-lignes**, prototype exploratoire, plutôt qu'un LLM rejeté ou abstentionniste. F1 val 0,507 / CV par projet 0,250. Ce choix est consultatif et soumis à l'accord sur l'intégration ; il n'est pas une validation sur le test.

[FAIT] Réutiliser la baseline figée, pas entraîner un nouvel estimateur au démarrage. Artifact `baselines/tfidf-lr-frozen.pkl`, SHA256 `65c295bac7fe993562d6d6f2b8c4088c39bf20b1f10b44eef7a3ec8564fb6056`. Charger uniquement ce fichier local vérifié, jamais un pickle uploadé par l'utilisateur. Les versions sklearn/numpy sont épinglées dans les journaux. Reprendre le vectoriseur et la LR existants par import du helper, sans recopier les règles de delivery_agents/operations.py.

[FAIT] Nouveaux fichiers à implémenter après accord :

- `ci_extraction/service.py` : entrée log et contexte du job, aucune lecture de dépôt ou shell ; limite 12 000 caractères avec refus explicite des logs trop longs, pas de troncature silencieuse. Calcul LR ligne et bloc contigu. Validation stricte des bornes et de la citation exacte dans le log reçu. Repli : première ligne au motif d'erreur figé ; en l'absence de preuve valide, abstention.
- `ci_extraction/server_extension.py` : mixin POST `/analysis/ci-extraction`, authentification existante `auth(write=True)`, vérification Origin, content type, body limit, erreurs bornées. Aucune commande ni exécution de remédiation. Route nouvelle distincte de la classification historique 1.01 ; cette dernière ne doit pas être présentée comme un extracteur entraîné.
- `ci_extraction/dashboard.js` : panneau d'extraction, chargement/erreur/état vide, affichage par `textContent` du passage, source et limites ; badge **Règles automatiques** pour LR et repli. Le badge Explication IA n'est pas utilisé puisqu'aucun LLM ne serait servi par ce panneau. Chargement d'un asset dédié.
- `tests_ci_extraction/` : validation, référence hors log, dépassement de budget, modèle absent/hash erroné, erreur de score/repli, authentification et non-régression du serveur. Tests unittest uniquement, aucun réseau LLM réel.

[FAIT] Contrat proposé : `{status, facts, analysis, validation:{source,schema_ok,references_ok,attempts}, evidence_ids, authorizes_execution:false}`. Source `tfidf_logistic_lines` ou `rules_fallback`, preuve `LOG-001` liée au log fourni, aucun label de famille ni causalité affirmée. Au-delà du budget ou données manquantes : needs_data. Erreurs interceptées : error. Aucun span inventé pour faire paraître le résultat complet.

## Diff minimal proposé des fichiers existants — ne pas appliquer

```diff
--- a/model_workflow/server.py
+++ b/model_workflow/server.py
@@
 from analysis_services.server_extension import AnalysisRuntimeMixin, AnalysisHandlerMixin, execute_analysis
+from ci_extraction.server_extension import CiExtractionHandlerMixin
@@
-class Handler(AnalysisHandlerMixin, BaseHandler):
+class Handler(CiExtractionHandlerMixin, AnalysisHandlerMixin, BaseHandler):
```

[FAIT] Le mixin proposé délègue tous les chemins non concernés à `super()`. Il ne modifie pas Runtime, le worker, les routes 2.03, le garde-fou existant, ni les deux analyses 3.06/4.09. Le traitement LR local devra avoir un délai mesuré et borné avant activation ; l'utilisation de la file existante sera nécessaire si le délai ne peut pas être garanti.

```diff
--- a/model_workflow/dashboard.html
+++ b/model_workflow/dashboard.html
@@
 <h1>Intelligent Delivery Platform · 31 modèles personnalisés</h1>
+<script src="/analysis/assets/ci-extraction.js" defer></script>
```

[FAIT] L'asset proposé insère un panneau autonome après le chargement du DOM et réutilise l'helper `api` authentifié existant. Ces diffs sont une **proposition** : les nouveaux modules correspondants ne sont pas implémentés et le patch n'est pas encore applicable isolément. Aucun fichier existant édité. La ligne du front est montrée en UTF-8 ; le patch concret devra conserver l'encodage et les fins de ligne du fichier à l'édition.

[FAIT] Avant accord/édition : valider le nom de route et la coexistence avec la classification historique ; relire les limites de la baseline et les partages de passages entre projets. Après accord : implémentation additive, tests hors réseau, vérification API/front sur log public de développement (pas le test scellé), puis affichage de source et de statut. Aucune qualification d'expert, aucune autorisation d'exécution.
