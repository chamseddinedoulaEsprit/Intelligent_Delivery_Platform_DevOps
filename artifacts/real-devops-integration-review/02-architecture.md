# Proposition — un connecteur GitHub Actions public

[INTERPRÉTATION] Périmètre pilote : imports explicites de tentatives terminées,
à partir de dépôts publics. Un jeton CI personnel est facultatif et conservé
uniquement en mémoire durant la demande. Une erreur de lecture du run ou
de sa liste complète de jobs interdit tout import. Un log ou rapport
optionnel indisponible est indiqué dans le reçu, jamais remplacé.

## Parcours

1. L'administrateur prépare un dépôt Git local ordinaire, complet et enregistré
   en REAL, dans une racine autorisée. Le connecteur n'exécute pas de clone.
2. Le propriétaire lie explicitement ce dépôt à un nom GitHub public.
   La liaison est une déclaration : la présence du SHA vérifié localement
   confirme le contenu du commit, pas l'origine exclusive du dépôt.
3. Une demande d'import explicite collecte uniquement les API GET fermées.
4. Le SHA et les métadonnées du commit sont vérifiés via GitReader.
5. Une transaction crée un PipelineRun OBSERVED_IMPORT, ses JobRun,
   le reçu CI, les artefacts versionnés et les événements.
6. Le plan des analyses est préparé sans appel à 8005.
7. Le propriétaire consulte les faits, ouvre le Supervisor et demande
   explicitement une analyse avec son autorisation backend habituelle.

## Identité et intégrité

Une liaison CI appartient implicitement au propriétaire de son Repository.
Les services vérifient request.user avant tout accès réseau et tout retour
d'un run déjà importé. Le chemin distant est `owner/repo`, pas une URL
libre. Les identifiants distants sont positifs et les chaînes bornées.

Identité d'import : liaison + run_id GitHub + run_attempt. Une nouvelle
tentative devient un nouveau PipelineRun ; aucune tentative précédente
n'est écrasée. Le JobRun local porte attempt=1 dans ce snapshot de tentative ;
le numéro réel GitHub est conservé et affiché dans le reçu CI.

La collecte est finie et bornée : pagination limitée, corps de réponse
limité, durée globale et timeout réseau. Redirections interdites pour
les API JSON. Téléchargements de logs/archives uniquement vers des hôtes
GitHub de stockage explicitement reconnus, sans authentification transmise.
Aucun POST/PATCH/PUT/DELETE externe, aucun shell.

Les contenus sont contrôlés avant persistance par le garde existant de
contenu public. Cette détection n'est pas une garantie absolue de détection
de secrets arbitraires. Les exceptions ne contiennent ni corps ni URL signée.

## Représentation fidèle

- Aucune commande locale n'est attribuée aux jobs observés.
- Code de sortie absent de l'API : null, jamais déduit de success/failure.
- Durée : différence des horodatages distants, pas horloge monotone locale.
- Dépendances non exposées par l'API jobs : inconnues ; aucun DAG inventé.
- Pas de WORKFLOW_DEFINITION fabriqué ; 4.09 reste bloqué sans véritable DAG.
- Rapport JUnit : preuve CI_TEST_REPORT consultable, distincte de
  TEST_EXECUTIONS. Pas de faux triplet de reruns, seed ou environnement.
- L'origine conservatrice USER_IMPORT et l'attestation user_claim sont
  conservées par compatibilité avec le contrat v1 ; référence et producteur
  indiquent la collecte API. Ce n'est pas une attestation indépendante.

## Priorités suivantes, non implémentées

| Connecteur | API et dépendances | Priorité |
|---|---|---|
| Couverture 3.06 | Rapport au SHA exact, adaptateurs existants, transfert borné vers 8005 sans chemin client | P1 |
| SonarQube | GET mesures/issues, projet et revision, compte de lecture dédié | P1 |
| Docker | Registry HTTP API V2, manifest/digest/config ; aucune exécution de conteneur | P1 |
| Prometheus | GET query/query_range, fenêtres bornées, labels allowlist, contexte/cohorte | P1 |
| Kubernetes | GET/list des workloads et états ; RBAC lecture namespace, aucune commande exec ni patch | P2 |
| Grafana | Liens de dashboards, permissions dédiées, éviter la duplication des métriques | P2 |
| Jenkins/GitLab | Nouvelle implémentation seulement après URL accessible et contrat de permissions vérifié | P2 |

Pas de nouvelle version des analyseurs, ni de nouvel entraînement.
