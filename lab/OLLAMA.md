# Politique LLM locale et comparaison figée

Exécuter ces commandes dans **Ubuntu WSL** depuis la racine du workspace, avec `.venv-wsl/bin/python`. Le laboratoire conserve la baseline et l’agent déterministe ; la politique `llm` utilise réellement les appels de fonctions natifs d’Ollama. Aucun modèle n’est téléchargé, remplacé ou entraîné.

## Modèles et serveur observés

Ollama 0.30.11 et les modèles suivants sont installés dans `/home/chams/.ollama/models` :

Inventaire et paramètres : [ollama-models.json](ollama-models.json). Chaque campagne conserve aussi sa configuration réellement utilisée dans `comparison/config.json`.

| Modèle | Digest installé | Quantification | Taille sur disque |
|---|---|---|---|
| `qwen2.5:3b` | `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b` | Q4_K_M | environ 1,9 Go |
| `llama3.1:8b` | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` | Q4_K_M | environ 4,9 Go |

L’inspection a observé Python 3.12.3, environ 7,9 Go de RAM WSL et une NVIDIA RTX 3050 avec 4 Go de VRAM. Les ressources réellement utilisées pendant chaque bloc sont conservées dans `comparison/warmup/`. Llama utilise un partage CPU/GPU et a atteint le délai de 150 secondes sur un diagnostic de développement ; ce résultat est conservé. La capacité native des deux modèles a été vérifiée par un aller-retour avec une fonction inoffensive retournant un token imprévisible. La première tentative de Qwen comportait deux appels identiques ; les deux essais sont conservés, sans déduire la compatibilité du seul nom du modèle.

Le serveur était arrêté. `start_ollama_local.sh` démarre une instance du binaire existant sur **127.0.0.1:11434**, avec les modèles existants, un modèle chargé à la fois et des paramètres propres au processus. Le service systemd global reste inchangé. L’inspection n’a pas trouvé de serveur Windows accessible sur localhost ; les appels réellement exécutés utilisent le serveur Ubuntu. Aucun changement de pare-feu ou exposition publique.

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
.venv-wsl/bin/python -m pip install -r lab/requirements.ollama.lock.txt
bash lab/start_ollama_local.sh
ollama list
ollama show qwen2.5:3b
ollama show llama3.1:8b
export IDP_LAB_BATCH="llm-$(date -u +%Y%m%dT%H%M%SZ)"
.venv-wsl/bin/python -m lab.ollama_inspect
```

Pour un serveur existant à une autre adresse, `--base-url` / `IDP_OLLAMA_URL` peuvent désigner un loopback ou une IP privée explicitement choisie. Le laboratoire ne change pas son bind ni ses règles réseau. La connectivité Windows→WSL ou WSL→Windows dépend du réseau réel ; elle doit être vérifiée avant de choisir une autre URL. Ne pas utiliser `0.0.0.0` comme solution d’accès.

## Lancer un diagnostic

Le run doit déjà posséder les six fichiers de sa vue publique. Les identifiants sont opaques ; les noms et références des scénarios restent du côté du contrôleur.

```bash
export IDP_OLLAMA_MODEL=qwen2.5:3b
export IDP_OLLAMA_URL=http://127.0.0.1:11434
.venv-wsl/bin/python -m lab.llm \
  --run-id 415a02f697e34a5b8216c3e81529f380 \
  --model "$IDP_OLLAMA_MODEL" --base-url "$IDP_OLLAMA_URL" \
  --budget 7 --timeout 150 --max-result-chars 6000
```

Autre entrée intégrée au contrôleur :

```bash
.venv-wsl/bin/python -m lab.controller diagnose \
  --run-id 415a02f697e34a5b8216c3e81529f380 \
  --policy llm --model qwen2.5:3b \
  --ollama-url http://127.0.0.1:11434 --llm-timeout 150
```

Les traces sont ajoutées dans `results/<campagne>/standalone/`. Une invocation supplémentaire crée un nouveau fichier de tentative ; elle ne remplace pas le premier échec. Aucun diagnostic LLM n’écrase les résultats historiques de baseline ou agent.

## Contrats et limites d’exécution

Le modèle choisit ses lectures dans une boucle native. Outils : logs, tests, patch/configuration, services, comparaison structurelle et recherche d’incidents antérieurs éligibles. Ils sont liés au run courant : `{}` comme arguments, sauf `search_incidents` qui exige une chaîne `query`. Les noms, types, propriétés et longueurs sont validés. Aucun argument de chemin, commande shell ou outil d’injection/restauration. Les liens symboliques sortant de la vue sont refusés.

Le budget compte aussi les appels invalides et répétés. Un appel identique répété est refusé. Le délai inclut les consultations Ollama et les outils. Les résultats sont bornés ; pour la comparaison, les mêmes projections JSON sont préparées pour toutes les politiques. Les logs et documents sont des données non fiables ; le prompt le rappelle et le programme contrôle les actions indépendamment du texte.

Après la consultation native, une phase finale utilise le même modèle avec `format` JSON Schema et sans outils. Ce mécanisme structure la réponse finale ; il ne convertit jamais du JSON libre en appels d’outils. Le schéma est aussi validé côté programme. Les citations doivent pointer vers un fichier effectivement fourni et contenir un extrait exact fourni. Les IDs d’incidents doivent avoir été retournés par la recherche éligible. Une hypothèse causale demeure non confirmée, même avec une citation valide.

Si le modèle échoue, dépasse son délai, produit un appel interdit ou une réponse invalide, son échec est enregistré. Aucun remplacement par l’agent déterministe. Un échec technique n’est pas une abstention correcte. Les champs `schema_valid`, `evidence_valid`, `status`, `raw_final_response` et les erreurs restent séparés de la catégorie brute.

## Reproduire la comparaison

La campagne exécutée est `llm-20261002`. Pour conserver ses résultats, choisir un nouveau nom et exécuter l’inspection avant `prepare` :

```bash
.venv-wsl/bin/python -m lab.validation
.venv-wsl/bin/python -m lab.llm_campaign prepare
.venv-wsl/bin/python -m lab.llm_campaign verify
.venv-wsl/bin/python -m lab.llm_campaign run
.venv-wsl/bin/python -m lab.llm_campaign evaluate
```

`prepare` réutilise les neuf observations de `wsl-20261002` pour les tests de continuité. Il exécute les nouvelles probes avec les images existantes et des conteneurs jetables : échec npm, client pg mal configuré, deux causes de HTTP 500, contrats Flask permanents/instables et un parcours réel avec avertissement contrôlé. Les vues masquées, contradictoires et l’instruction trompeuse sont des transformations de preuves explicitement décrites. Ces probes ne représentent pas toutes un nouveau déploiement complet et ne modifient pas les services principaux.

Les références sont écrites avant collecte ; prompt, configuration, corpus et vues sont figés avant comparaison. `verify` refuse une modification du prompt ou des politiques après gel. Si l’on utilise des résultats nouveaux pour améliorer le prompt, ces cas doivent devenir du développement et de nouveaux cas doivent être préparés. Les premiers diagnostics utilisés pour mettre au point les contrats sont des cas de développement, conservés hors scoring.

Les politiques et les cas sont randomisés avec un seed enregistré. Les modèles s’exécutent en blocs pour limiter les rechargements GPU. Chargement initial, chargements résiduels, analyse et restaurations historiques sont séparés. Une seule répétition par modèle/cas/politique ; les répétitions de baseline/agent entre blocs ne sont pas de nouveaux incidents indépendants. Le même corpus et les mêmes outils sont autorisés pour chaque comparaison.

## Résultats et revue humaine

La campagne a réellement exécuté 38 diagnostics LLM sur 19 cas, sans timeout de comparaison. Avec catégorie correcte, schéma valide et citations fournies : agent déterministe 14/19, Llama 8/19, Qwen 0/19. Sur les 10 variantes nouvelles, Llama obtient 6/10 contre 5/10 pour les règles ; ces faibles effectifs n’établissent pas une supériorité générale. Qwen a 8/19 catégories brutes correctes, dont les réponses finales restent invalides.

Sur les cas connus projetés, baseline et agent obtiennent 9/9. La baseline avait 8/9 sur les anciens logs complets : la projection commune a supprimé le traceback à l’origine de sa mauvaise classification Redis. Les deux évaluations portent sur des entrées différentes ; l’ancien rapport n’est pas corrigé rétroactivement.

- [Rapport de comparaison](results/llm-20261002/comparison/REPORT.md), résultats JSON et `cases.csv`.
- `comparison/manifest.json`, `config.json`, `order.json` : protocole et empreintes.
- `comparison/diagnostics/` : consultations, réponses, schéma, erreurs, tokens et durées.
- `comparison/controller/` : références et exécutions brutes, inaccessibles aux outils du modèle.
- `comparison/human-review.csv` et `HUMAN_REVIEW.md` : grille à remplir ; aucun jugement documentaire/causal inventé.
- `results/llm-20261002/regression-tests.json` : tests logiciels réels avec clients simulés et Compose ; `ollama-inspection.json` et diagnostics : vrais appels Ollama distincts.

Les réponses invalides comptent comme `invalid_output` dans la matrice de confusion. La catégorie brute est exportée séparément pour distinguer une erreur de classement d’un problème de schéma ou de citation. Aucun gain de MTTR humain, aucune performance en production et aucune validation des cinq modèles supervisés.

Protocole : [appels d’outils natifs Ollama](https://docs.ollama.com/capabilities/tool-calling), [API chat et compteurs](https://docs.ollama.com/api/chat).
