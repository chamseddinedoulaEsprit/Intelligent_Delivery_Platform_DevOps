# Delivery workspace — prototype consultatif

Ce module ajoute un workflow centré sur les pipelines à l'application Django
existante. Il ne remplace ni les comptes Django, ni le lecteur Git, ni les
analyseurs, ni l'API 8005. Le code est additif ; son activation est soumise au
diff `artifacts/delivery-workspace-20261017/integration-proposee.diff`.

## Parcours

1. Se connecter avec son compte Django ; créer un projet et enregistrer un
   dépôt autorisé via les écrans existants.
2. Ouvrir `/workspace/`, choisir un dépôt SIMULATION et un commit importé.
3. Préparer un pipeline. Le manifest est fermé, les commandes sont celles du
   registre 1D. La préparation n'exécute rien.
4. Cliquer « Lancer la simulation ». Un ExecutionTicket unique est créé.
   `delivery_worker` utilise le runner 1D : vrais processus sur les seuls
   fichiers de démonstration approuvés, délais/sorties bornés, aucun déploiement.
5. Examiner les logs, tentatives, codes de sortie, états et preuves. Les
   événements créent des analyses READY ou WAITING_DATA avec messages précis.
6. Connecter son propre jeton 8005 depuis l'accueil, puis demander une analyse
   prête. Le worker `portal_worker` existant reste le seul client d'exécution
   des analyseurs. Son POST est l'autorité pour le rôle operator/admin.
7. Actualiser les résultats. Le moteur communiqué par le backend est affiché ;
   un modèle absent de la réponse est explicitement « non communiqué ».

## Données et règles

- Artifact : JSON borné à 192 Kio, type fermé, origine, producteur, dates,
  SHA256, pipeline et job facultatif. Dépôt et commit sont ceux du pipeline.
  Une empreinte prouve l'intégrité, pas la vérité d'un rapport importé.
- Les preuves et événements utilisent la protection d'immutabilité 1D.
  Le SQL administratif brut reste hors de cette protection applicative.
- WorkflowEvent : un événement par clé et pipeline. AnalysisRun : un couple
  événement/analyseur unique, preuves et entrées figées après soumission.
- InterventionProposal : preuve ACTION_PROPOSAL du même pipeline, contrainte
  SQL `authorizes_execution=False`. Aucun bouton d'exécution d'intervention.
- Les tokens restent dans les sessions serveur existantes. L'analyse réutilise
  bind_run/run_token et les contrôles d'utilisateur, expiration et génération.
- Les imports sont USER_IMPORT, jamais présentés comme mesurés. Les fixtures
  synthétiques importées sont SYNTHETIC_TEST. Les mesures du runner restent
  MEASURED_SIMULATION, jamais des résultats de production.
- La détection de secrets couvre les valeurs connues et motifs reconnus ; elle
  ne garantit pas la détection de tout secret arbitraire. Ne pas importer de
  journaux sensibles. Les templates échappent le contenu.
- Les listes sont bornées : 100 commits à sélectionner, 100 pipelines en
  analytique, 100 preuves affichées. Les métriques ne mélangent pas dépôts,
  modes et manifests. L'absence de donnée ne produit ni zéro ni succès fictif.

## Exemples de preuves importables

Le type indique une preuve, pas une commande. Les champs de la requête d'un
analyseur sont filtrés par son registre. Exemples de structures **sans valeurs
inventées** à renseigner à partir de vos rapports :

| Type | Champs attendus |
|---|---|
| INCIDENT_HISTORY | documents[] avec ids, texte et dates de disponibilité |
| COMPONENT_MAP | components[] avec locations et signatures observables |
| TEST_EXECUTIONS | test_attempts[] : test, commit, environnement, artefact, seed, ordre, résultat, logs ; decision_at |
| DEPENDENCY_MANIFEST | manifest_type, manifest_text avec versions résolues |
| EXPECTED_CONFIG | expected_config, reference_version |
| OBSERVED_CONFIG | current_config ; approved_changes facultatif |
| IAC_RESOURCES | iac_resources[], decision_at |
| PIPELINE_STATES | pipeline_graph avec nodes, edges et source ; decision_at |
| ACTION_PROPOSAL | action + checks pour 2.01 ; candidates[] pour 2.08 |
| ACTION_POLICY | policy, decision_at |

Le backend reste responsable de la validation métier complète. Un rapport
contenant les noms des champs sans observations valides peut encore être
refusé par l'analyseur ; le résultat sera affiché comme incomplet ou en échec.

## Limites fonctionnelles connues

- **3.06** : le backend actuel reçoit des chemins locaux. Le nouveau portail
  refuse leur transmission et garde cette analyse bloquée jusqu'à un
  connecteur sûr pour les rapports et sources épinglées. Aucune fausse analyse
  de couverture n'est produite.
- Pas de collecte CI distante authentifiée/webhook GitHub ni de pipeline REAL
  exécuté. Les dépôts REAL restent gérés en lecture seule par les écrans 1C.
- La fixture unittest donne l'état du job, pas des reruns individuels ni un
  rapport de couverture. Ceux-ci ne sont pas fabriqués.
- Une seule exécution fournit des durées de jobs mais pas une médiane de dix
  runs : 4.09 reçoit samples=1 et low_confidence. Un job non exécuté empêche le
  calcul complet du chemin critique.
- Pas de relance automatique d'une soumission backend ambiguë, d'un ticket
  interrompu ou d'une analyse déjà terminée. Une nouvelle demande doit être
  revue ; aucun résultat historique n'est écrasé pour masquer un échec.
- La file locale est un prototype mono-machine SQLite. Pas de garantie
  distribuée, de sandbox pour code arbitraire, de quota global multi-utilisateur
  ou de reprise après crash. Ne pas l'exposer comme service de production.
- Les modèles restent prototypes ; les scores 1.01 et 1.02 sont leurs limites
  historiques, pas une nouvelle évaluation. Aucun entraînement, aucune
  ouverture du test scellé de 21 exemples.

## Vérifier avant activation

Depuis la racine, sans installation et sans migration de la base applicative :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\delivery-workspace-20261017\verify.py
```

Les tests réels du runner utilisent des dépôts Git temporaires avec dates et
identités fixes. Les tests réseau remplacent explicitement 8005 : ils testent
le contrat d'intégration et les refus, pas les performances d'un LLM réel.

## Après validation du diff et des migrations seulement

Le diff d'activation concerne settings.py, urls.py et base.html. Il faut
appliquer workflow 0002 puis delivery 0001, après une sauvegarde SQLite vérifiée.
Ne pas utiliser review_settings pour démarrer une application persistante.

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py migrate workflow 0002
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py migrate delivery 0001
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py seed_delivery_demo --username VOTRE_COMPTE_DJANGO
```

Trois terminaux pour les services locaux, après vérification des ports :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py runserver 127.0.0.1:8006 --noreload
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py delivery_worker
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py portal_worker
```

L'API 8005 et Ollama restent des services séparés, configurés comme auparavant.
Le compte Django n'est jamais créé avec un mot de passe partagé par ces outils.
