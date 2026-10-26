# Socle hybride — étape 1 — prototype

[FAIT] Le code collecte et calcule ; le LLM explique les faits fournis ; le
code contrôle la réponse. Aucune exécution, installation, fine-tuning ou
intégration API/front réalisée par ce module.

[FAIT] `Analyzer` définit `collect`, `compute_facts`, `build_prompt`, `schema`,
`validators`, `template` et le filtre optionnel `use_llm`. `Registry` associe
des instances à des identifiants et interdit leur écrasement. Le registre global
est vide à cette étape : les quatre analyseurs viennent aux étapes 2 à 5.

```python
from analysis_framework import Registry, FrameworkOllamaClient, analyze
registry = Registry()
# registry.register(instance_d_analyseur) aux étapes suivantes
# client = FrameworkOllamaClient(model=tag_explicitement_choisi, timeout=120)
# result = analyze("4.09", inputs, registry=registry, client=client)
```

[FAIT] Aucun modèle ni connexion réseau implicite : sans client, le gabarit
contrôlé est utilisé avec `source=rules`. Avec un client, deux réponses
invalides maximum puis `template_fallback`. Un retry de transport par tentative
par défaut, configurable de 0 à 2 ; l'épuisement du transport mène directement
au gabarit. `attempts` compte les réponses validées, JSON cassé compris ;
`transport_attempts` compte tous les appels. Un arrêt `done_reason=length`
est un rejet, même si le JSON est syntaxiquement valide. Aucun JSON réparé.

[FAIT] Réutilisation par import : `LLMClient`, `FakeLLMClient`, `parse_object`,
`TransportError`, `InvalidJSONError`, `Audit`, `canonical`, `schema_errors`,
`validate_evidence`, `validate_numbers`, `walk` et `lab.llm.OllamaClient`.
Le pipeline historique `explain` reste inchangé : sa consigne fixe, son contrôle
numérique sans unités et ses compteurs ne satisfont pas le nouveau contrat.
L'orchestrateur utilise ses briques, sans recopier parsing, transport, schéma,
contrôle des evidence_ids, sérialisation ni calcul des empreintes.

[FAIT] Le transport utilise JSON forcé par schéma, température 0, seed 42,
`think=false`, requêtes non streaming et timeout configurable. Les budgets
par défaut sont 4 096 tokens de contexte et 512 tokens de sortie ; aucun
téléchargement de modèle. Le client est une instance par analyse, non partagée
entre appels concurrents. Les exceptions sont transformées en contrat `error`
ou `needs_data`, sans propager détails de transport ni secrets.

[FAIT] Contrat : `analyzer`, `status` (`ok|needs_data|error`), `facts`, `analysis`,
`validation` (`source`, `schema_ok`, `references_ok`, `numbers_ok`, `attempts`),
`evidence_ids`, `status_label=prototype`. Champs supplémentaires de validation :
`transport_attempts` et `errors`. Les nombres faux ne rendent pas mécaniquement
les références fausses : les deux indicateurs sont séparés. Un gabarit invalide
produit `error`, jamais une réponse non contrôlée.

## Quantités et tolérances

[FAIT] Les unités des faits numériques sont explicites : suffixes `_s` ou
`_seconds`, `_min` ou `_minutes`, `_pct` ou `_percent`. Aucun ratio converti
implicitement en pourcentage. Conversion de contrôle minutes → secondes :
×60. Tolérance : 0,005 seconde pour les secondes, 0,005 minute (0,3 seconde)
pour les minutes. Pourcentages arrondis : demi-unité du dernier chiffre affiché
(33,3 % : ±0,05 point ; 33 % : ±0,5 point). Nombres sans unité : contrôle du
socle à ±0,005, pas de validation dimensionnelle implicite.

[FAIT] Les identifiants, dates ISO, numéros explicitement introduits par
« étape »/« step », fichiers, lignes, code et citations exactes sont exclus
du contrôle de quantités. Ces champs doivent être vérifiés par les validateurs
de domaine (bornes, citation exacte, identifiants autorisés), aux étapes suivantes.
Les valeurs numériques structurées sont contrôlées également. Les nombres du
code ou des IDs n'autorisent jamais des affirmations quantitatives.

[INTERPRÉTATION] Une quantité conforme ou une preuve existante ne garantit ni
pertinence sémantique ni causalité. Les validateurs de domaine sont nécessaires
pour empêcher une citation correcte mais sans lien avec l'affirmation.

## Journaux et vérification

[FAIT] `artifacts/runs/<UTC>-<uuid>/` conserve entrée, faits, prompts, sortie
brute, motifs d'arrêt, validations, modèle et résultat. Chaque événement reçoit
le SHA256 de son JSON canonique via `explainer_core.pipeline.Audit`. Les secrets
des champs connus sont expurgés par ce socle ; éviter de fournir des secrets
dans les logs libres, dont la détection n'est pas garantie. Une erreur d'écriture
des journaux interdit un résultat réussi.

```powershell
python -m unittest discover -s tests_analysis_framework -v
python -m unittest discover -s tests_explainers -p test_core.py -v
```

[FAIT] Dépendances déjà décrites dans `requirements-explainers.txt`, inchangé :
`jsonschema==4.23.0`, `PyYAML==6.0.1`. Rien installé. Si elles manquent :

```powershell
python -m pip install -r requirements-explainers.txt
```

[FAIT] Les fixtures des tests sont artificielles et servent exclusivement
aux tests unitaires ; aucune donnée d'évaluation ou d'apprentissage créée.
1.01 : test fermé, suggestion de passage uniquement. 1.04 : aucun corpus
admissible, futures explications limitées aux hypothèses sur faits de reruns.
