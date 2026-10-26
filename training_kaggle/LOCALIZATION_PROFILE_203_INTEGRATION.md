# Séparation des deux périmètres « 2.03 »

Mise à jour : 10 octobre 2026.

Le dépôt contient deux tâches distinctes qui portent actuellement le même
identifiant métier :

| Voie | Fonction | Entrée et sortie | État |
|---|---|---|---|
| Plateforme `model_workflow`, profil 2.03 | Localisation au niveau composant/configuration, par exemple le paramètre Redis `db` | Signatures de logs et composants ; décision `localized`/`unknown`, justification structurée | Profil consultatif Llama 3.1 existant ; aucun Qwen fine-tuné |
| Expérience Qwen du dossier `training_kaggle` | Localisation de fichiers de code sur Defects4J | Trace, extraits de source, candidats ; `ranked_files`, `evidence_ids`, abstention | Adaptateur QLoRA expérimental sous labels faibles patch-file-overlap |

Les contrats ne sont pas interchangeables. Le garde-fou de code localisé dans
`model_workflow/localization_guard.py` attend `tool_outputs.candidates` et
`evidence` ; il contrôle `ranked_files` et les citations de preuve associées.
Le profil runtime 2.03 actuel reçoit `components` et produit une décision
`localized`/`unknown`. Brancher ce garde-fou dans `review_v21.propose` ou dans
le runtime existant serait incorrect et risquerait de rejeter ou déformer ses
réponses.

## Frontière d’intégration recommandée

Conserver la voie de code comme capacité séparée, avec un identifiant runtime
distinct (par exemple `2.03-code-localization`) et son propre schéma/API. Une
frontière d’orchestration réutilisable est maintenant préparée dans
`../model_workflow/code_localization.py`. À ce point d’entrée dédié :

1. recevoir un objet d’incident conforme au corpus Defects4J, sans métadonnées
   de référence patch ;
2. appeler explicitement Qwen de base (l’adaptateur reste optionnel et
   désactivé par défaut) ;
3. faire passer le texte généré dans `guard_localization_response` ;
4. transmettre au client uniquement le candidat accepté ou l’abstention
   fail-closed, avec les erreurs de garde-fou dans l’audit ;
5. ne jamais déclencher d’action automatique.

La fonction `localize_code(request, generate)` valide la requête, appelle le
backend injecté puis fait passer sa sortie par le garde-fou. Elle refuse les
références de patch dans l’entrée. Aucun backend Qwen n’est configuré dans le
runtime de la plateforme à cette étape : l’intégration HTTP et le chargement du
modèle restent à faire quand un point d’inférence Qwen sera choisi.

Une route HTTP dédiée est maintenant présente dans `model_workflow/server.py` :
`POST /api/code-localization`. Elle exige l’authentification opérateur,
respecte la limite de corps existante, refuse les origines externes et retourne
uniquement le résultat protégé. Elle reste désactivée par défaut ; pour l’activer
il faut définir `IDP_CODE_LOCALIZATION_OLLAMA_MODEL` avec un tag Ollama installé.
`IDP_OLLAMA_URL` peut préciser le serveur Ollama privé. Ce backend appelle le
tag Ollama explicitement configuré ; il ne charge pas l’adaptateur Hugging Face
QLoRA. Un tag de base Qwen serait donc une inférence de base, pas le modèle
fine-tuné.

L’adaptateur faible n’a pas prouvé sa valeur : sur les huit validations, la
base a 4 sorties conformes et l’adaptateur 3 ; le garde-fou fichier-preuve
accepte respectivement 4 et 2 réponses. Le routeur doit donc choisir la base
tant qu’une évaluation indépendante plus large n’établit pas un gain.

## Vérifications effectuées

- Le garde-fou accepte une réponse candidate avec chemin autorisé et ID de
  preuve associé.
- Il rejette les preuves absentes, les citations qui ne pointent que vers la
  trace sans référence à la preuve du candidat, les chemins inconnus et le JSON
  mal formé ; ces cas deviennent des abstentions explicites.
- Il accepte une abstention conforme et conserve `authorizes_execution=false`.
- `python -m unittest model_workflow.test_localization_guard -v` : 5 tests OK.
- `python -m unittest model_workflow.test_code_localization -v` : 6 tests OK.

La route est implémentée mais n’a pas été appelée en bout en bout : le CLI
Ollama est absent, donc aucun tag installé n’a pu être confirmé ; de plus, le
venv courant ne contient pas `jsonschema`, requis pour importer le serveur. La
route ne doit pas modifier le profil 2.03 de configuration existant. Pour
servir l’adaptateur HF, il faudra ajouter un backend Transformers ou un serveur
d’inférence compatible, puis le tester séparément.
