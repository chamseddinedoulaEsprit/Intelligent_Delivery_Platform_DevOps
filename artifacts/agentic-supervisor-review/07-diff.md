# Diff proposé — non appliqué

[FAIT] Trois fichiers existants modifiés dans la copie seulement. Tous les ajouts sont sous `devops_portal/supervisor/`.

| Fichier | Opération |
|---|---|
| devops_portal/delivery/templates/delivery/pipeline.html | Modifié |
| devops_portal/portal/settings.py | Modifié |
| devops_portal/portal/urls.py | Modifié |
| devops_portal/supervisor/__init__.py | Ajouté |
| devops_portal/supervisor/advisor.py | Ajouté |
| devops_portal/supervisor/apps.py | Ajouté |
| devops_portal/supervisor/migrations/0001_initial.py | Ajouté |
| devops_portal/supervisor/migrations/__init__.py | Ajouté |
| devops_portal/supervisor/models.py | Ajouté |
| devops_portal/supervisor/registry.py | Ajouté |
| devops_portal/supervisor/schema_settings.py | Ajouté |
| devops_portal/supervisor/services.py | Ajouté |
| devops_portal/supervisor/templates/supervisor/detail.html | Ajouté |
| devops_portal/supervisor/templates/supervisor/start.html | Ajouté |
| devops_portal/supervisor/test_advisor.py | Ajouté |
| devops_portal/supervisor/test_settings.py | Ajouté |
| devops_portal/supervisor/tests.py | Ajouté |
| devops_portal/supervisor/tools.py | Ajouté |
| devops_portal/supervisor/urls.py | Ajouté |
| devops_portal/supervisor/views.py | Ajouté |

`integration-proposee.diff` est le diff complet, y compris la migration. `migration-proposee.diff` est son extrait de migration pour validation séparée : ne pas appliquer les deux patches cumulativement. Les SHA256 avant/après figurent dans `verification.json`.

Les fichiers `supervisor/test_settings.py` et `schema_settings.py` sont des configurations explicites de tests en mémoire. L'application réelle doit utiliser `portal.settings`, jamais ces configurations. La migration `supervisor 0001` crée seulement Investigation et InvestigationStep et leurs contraintes ; aucune transformation historique.

Application au portail, sauvegarde, migration et redémarrage nécessitent une validation ultérieure. Aucune commande d'application n'a été exécutée.
