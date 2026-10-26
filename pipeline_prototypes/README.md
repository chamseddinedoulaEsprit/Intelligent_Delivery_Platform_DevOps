# Seven DevOps prototypes — 13 October 2026

[FAIT] Prototype consultatif ; aucune action exécutée, aucun corpus/cible LLM.
Cette livraison n'active aucun des sept profils dans l'application existante.
Elle prépare les fonctions, contrôles, données admissibles et résultats réellement
exécutés ; les parties bloquées restent needs_data. Test 1.01 fermé.

| ID | Moteur | Limite principale |
|---|---|---|
| 1.02 | LR / RF / XGB / LGBM, GADFPD v1 | test petit, historique observable meilleur ; pas de promotion |
| 2.01 | contrôles de politique existants | résultats d'actions et impacts réels manquants : scores null |
| 2.02 | baseline anomalies + dossier via analysis_framework | benchmark seul système, pas d'explications humaines annotées |
| 2.08 | ordre de politique existant + métriques ranking | grades indépendants d'alternatives manquants |
| 3.03 | requêtes OSV par version + graphe lock | pas de résolution Maven ni transitives requirements non verrouillé |
| 3.04 | diff structurel importé + règles explicites | autorisation/sévérité inconnues sans politique ; annotations limitées |
| 4.02 | propagation DAG importée + GraphSAGE candidat | snapshots downstream horodatés et labels manquants |

[FAIT] Les sept fonctions de `service.py` renvoient le contrat commun
analyzer/status/facts/analysis/validation/evidence_ids/status_label et
authorizes_execution=false. Les API ne renvoient pas 0,81 ou 0,88 parce que ces
valeurs figuraient dans les exemples de la demande. Une information manquante
reste null/needs_data. Erreur d'entrée/outil : error, sans traceback vers le client.

## Reproduction sans installation

```powershell
python -m pipeline_prototypes.run_tests
python -m pipeline_prototypes.fetch_gadfpd --out pipeline_prototypes/data/raw/gadfpd-reproduction
python -m pipeline_prototypes.source_audit --out artifacts/seven-sources-reproduction
python -m pipeline_prototypes.training --csv pipeline_prototypes/data/raw/gadfpd-v1/final_research_dataset_MASTER.csv --out artifacts/pipeline102-reproduction
python -m pipeline_prototypes.audit_cfgdrift --source pipeline_prototypes/data/raw/cfgdrift-v1 --out artifacts/cfgdrift-reproduction
python -m pipeline_prototypes.cli --idea 3.04 --input observations.json
```

[FAIT] Le run ML réalisé est dans artifacts/seven-prototypes-20261013/pipeline-failure-ml-attempt2.
**Ne pas relancer sur son test pour régler les paramètres.** La commande de
reproduction ci-dessus reproduit un protocole, pas un nouveau test indépendant.
Le protocole a été écrit avant les entraînements. Tentative initiale interrompue
avant fit à cause d'une clé NaN dans le rapport JSON : conservée ; correction
de sérialisation uniquement, aucune modification des règles de sélection.

[FAIT] GADFPD attribué à Joshua Faruna et Funmilayo Sanusi, version 1,
DOI 10.17632/mggwn7rj9f.1, CC BY 4.0. Les transformations, exclusions et versions
sont consignées. Le fichier brut peut contenir des métadonnées personnelles
publiques : elles ne sont pas des features ni copiées dans les partitions ML.

## FastAPI, séparé et non lancé

[FAIT] `api.create_app` expose les sept chemins de la demande. FastAPI/uvicorn
absents localement ; aucune installation effectuée. Créer un environnement
distinct dans le dépôt seulement si souhaité :

```powershell
python -m venv .venv-seven-prototypes
.\.venv-seven-prototypes\Scripts\python.exe -m pip install -r pipeline_prototypes/requirements-optional.txt
```

[FAIT] Choisir un jeton local d'au moins 32 caractères via
IDP_PROTOTYPE_API_TOKEN (ne pas le coller dans les journaux ni dans le chat), puis :

```powershell
.\.venv-seven-prototypes\Scripts\python.exe -m uvicorn pipeline_prototypes.api:create_app --factory --host 127.0.0.1 --port 8006
```

[FAIT] Bearer requis, pas d'origines cross-site, body borné ; endpoints synchrones
FastAPI exécutés en threadpool. OSV borne les attentes à 60 secondes par client,
pas d'action opérationnelle. Ce serveur n'est pas un remplacement automatique
du serveur authentifié 8005 ; son enregistrement nécessiterait un diff approuvé.

[FAIT] Les entrées riches ne sont pas interchangeables avec les exemples réduits :
2.01 exige décision horodatée + action destructrice/réversible + contrôles ;
2.08 exige candidats/politique sourcés ; 4.02 exige le pipeline_graph typé
de l'application. Les probabilités apprises sont absentes tant qu'aucun modèle
indépendamment évalué n'existe pour ces tâches.

[FAIT] 3.03 : fournir manifest_type/manifest_text, ou packages exacts avec
id/ecosystem/name/version, roots, dependencies et transitives_complete. OSV
fait le matching des versions ; fixed_versions_declared n'est pas une mise à
jour testée et fixed_version reste null sans validation. Risque CVSS/exploit/
exposition : aucun nombre par défaut pour les données absentes.

[FAIT] 3.04 : expected_config/current_config/reference_version requis ; format
JSON/YAML ; Terraform nécessite python-hcl2, non installé. Les arrays sont
comparés atomiquement par le moteur existant ; toutes les différences ne sont
ni des erreurs, ni des modifications non autorisées.

[FAIT] GraphSAGE est un candidat de code, pas un modèle entraîné. Les métriques
ranking vérifient des grades indépendants ; pas de labels de succès déduits
de la causalité RCA ou de l'existence d'un patch SWE-bench.

[INTERPRÉTATION] Ne pas présenter sept contrats/API prêts comme sept modèles
fiables. Rapport final et manifest dans artifacts/seven-prototypes-20261013/.
