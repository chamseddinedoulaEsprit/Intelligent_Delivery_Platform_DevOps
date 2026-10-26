# État des analyses 3.06 / 4.09 — 13 octobre 2026

[FAIT] Les parties algorithmiques, services Python, schémas, adaptateur de
transport applicatif et composants d'intégration sont écrits. Les fichiers
existants du serveur et du dashboard ne sont pas modifiés : leur diff proposé
est `artifacts/explainers-integration-proposed.diff`, à valider avant édition.

[FAIT] Le calcul du chemin critique importe `critical` et `graph` depuis
`delivery_agents.operations`. Les durées sont adaptées entre secondes et
minutes. Les débuts/fins au plus tôt, non exposés par l'ancienne fonction,
sont obtenus par des requêtes sur les sous-graphes ancêtres au même calcul.
La décision de couverture importe `compute('3.06', ...)` après identification
des lignes exécutables par les adaptateurs. Aucun de ces calculs n'a été copié
ou modifié dans `delivery_agents/operations.py`.

## Vérifications exécutées

[FAIT] Commande : `python -m unittest discover -s tests_explainers -v`.
**42 tests passent** avec le Python Anaconda existant. Cela inclut huit
graphes de référence (chaîne, diamant, indépendants, matrix logique, cycle,
dépendance absente, égalité, nœud unique), huit cas de couverture, les quatre
formats, les comparaisons aux calculs existants et un véritable diff Git dans
un dépôt temporaire créé par le test. Les cas de test ne sont pas des mesures
de qualité LLM sur des données réelles.

[FAIT] Les tests de collecte GitHub, d'authentification du handler, de file,
de cache et de rate limit utilisent des réponses ou objets simulés. Les tests
LLM utilisent FakeLLMClient ou un transport simulé. **Aucun appel réel GitHub
ou LLM n'a été exécuté dans cette campagne de tests.** Les tests vérifient
notamment référence inventée, nombre inventé, JSON cassé, retries, troncature,
repli, annulation et confinement du chemin du rapport.

[FAIT] Le contrôle `Get-Content analysis_services/dashboard.js -Raw |
node --input-type=module --check` passe. Il s'agit d'un contrôle syntaxique,
pas d'un rendu ni d'un test navigateur. Une première commande utilisant `<`
a été refusée par le parseur PowerShell avant exécution ; elle a été remplacée
par le pipe PowerShell ci-dessus.

[FAIT] Un premier test `covered` sans GAP a révélé l'absence d'une citation
structurée dans le gabarit. La correction ajoute un champ evidence_ids au
schéma et au gabarit de couverture ; la suite complète passe ensuite. Aucun
garde-fou existant n'a été assoupli.

[FAIT] L'appel réel de la fonction publique de couverture avec un rapport
absent retourne `needs_data`, le contrat complet et aucune exception.
La `.venv` locale n'a toujours ni jsonschema ni PyYAML ; aucune installation
n'a été effectuée. Commande à exécuter par l'utilisateur :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-explainers.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests_explainers -v
```

## Intégration prête à examiner

[FAIT] `AppLLMClient` utilise `lab.llm.OllamaClient`, le transport existant.
Sans choix explicite, il utilise `profile(idea)['alias']` de
`model_workflow.review_v21`. Les options existantes sont conservées :
temperature=0, seed=42, num_ctx=4096, num_predict=320, keep_alive=0,
timeout par appel=120 secondes. LLM_MODEL permet un choix explicite pour une
future comparaison ; aucun modèle n'est choisi ou téléchargé ici.

[FAIT] L'extraction accepte un seul objet JSON éventuellement entouré de
texte ou de fences, conserve le texte brut et ne répare jamais un JSON
cassé. La validation de schéma et de références est ensuite appliquée.
Les logs distinguent app_ollama, fake et template-only, et conservent le
nom du modèle, la sortie, le motif d'arrêt disponible et les empreintes.

[FAIT] Les fonctions publiques sont `analyze_critical_path(repo, workflow,
runs=10)` et `analyze_change_coverage(base, head, coverage_path)`. Elles
retournent status/facts/analysis/validation/evidence_ids sur leurs chemins
de succès et d'erreur. Les erreurs non validables ne produisent aucune
explication LLM acceptée ; schema_ok/references_ok restent false.

[FAIT] Le diff proposé ajoute les deux routes par mixin, un branchement du
worker pour les analyses et le montage du module UI. L'extension utilise
la file, les jobs durables et l'authentification déjà présents. La modification
n'est **pas appliquée**, donc ces routes et panneaux ne sont pas actifs.

## Limites et étape 8 non exécutée

[INCONNU] Aucun scénario réel depuis l'API enregistrée jusqu'à l'affichage
n'a été exécuté. Il nécessite la validation du diff, les dépendances dans
l'environnement du serveur, le serveur Ubuntu/WSL, un workflow public choisi
et un rapport de couverture réellement rattaché au head étudié.
Le runtime existant utilise fcntl, absent du Python Windows inspecté ; aucun
contournement ni modification du runtime n'a été fait.

[INTERPRÉTATION] Contrôles manuels après intégration : authentification et
accès propriétaire au job, affichage des badges, état vide/chargement/erreur,
chemin critique et durées, avertissements low_confidence, GAP et suggestions,
accord des chiffres affichés avec facts, intérêt réel de l'explication.
La grille de revue humaine jointe reste vide.

[FAIT] La collecte exclut et rapporte les runs dont le YAML diffère ou dont
les jobs sont manquants/skipped/ambiguës. Matrix : maximum par run puis
médiane ; matrices dynamiques et workflows réutilisables non développés
retournent needs_data. Une pause rate limit supérieure au budget est reportée,
pas exécutée indéfiniment. Le cache reste disponible pour une reprise.

[INTERPRÉTATION] Le DAG suppose ressources parallèles illimitées et exclut
files de runners, calendriers et approvals. Les scénarios de split supposent
travail divisible et absence de surcoût ; les dépendances retirées doivent
être vérifiées par un humain. Aucun scénario n'est exécuté.

[FAIT] Les rapports sans métadonnée commit_sha sont marqués
coverage_revision_verified=false : une correspondance avec head n'est pas
prouvée. Les lignes non exécutables et suppressions seules sont exclues du
dénominateur. Les fonctions non Python sont des indications regex non
vérifiées ; les tests existants sont repérés par leur nom. Les extraits sont
bornés et la coupe est indiquée.

[INTERPRÉTATION] Les validateurs contrôlent la mécanique des IDs, les formes
explicites de fichiers/fonctions/lignes et les nombres fournis ou convertis
par le code. Ils ne prouvent ni pertinence sémantique, ni unités correctement
attribuées, ni exhaustivité des mentions libres, ni causalité.
Le timeout de 120 secondes est par appel : avec les retries, la durée totale
peut être supérieure. L'annulation reste coopérative aux frontières d'I/O.

[FAIT] Pas de fine-tuning, corpus, notebook Kaggle, modèle installé ou clé
lue dans auth.json. Les fonctions existantes et le profil 2.03 sont intacts.

[INTERPRÉTATION] Statut : **prototype**. Les tests passants ne constituent
pas une preuve de deux modèles fiables ni de la valeur ajoutée du LLM.
Prochaine étape : validation du diff puis test API → file → service → affichage.
