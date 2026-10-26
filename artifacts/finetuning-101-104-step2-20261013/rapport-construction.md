# Étape 2 — Corpus d'extraction 1.01 — 13 octobre 2026

[FAIT] Construction exécutée avec LogChunks 1.0.0 uniquement, données déclarées CC BY 4.0 par l'archive Dataset Zenodo. Aucune famille d'échec dans la cible. Aucun corpus historique synthétique, aucune donnée Workflow Failure, aucun entraînement ni appel de modèle. Statut : prototype.

## Seuil et point d'arrêt

| Partition | Exemples comptés | Projets comptés | Cible |
| --- | ---: | ---: | --- |
| train | 112 | 32 | Passage décisif, status=ok |
| val | 20 | 6 | Passage décisif, status=ok |
| test | 21 | 8 | Passage décisif, status=ok |
| Total | 153 | 46 | Aucune famille, aucune abstention fabriquée |

[FAIT] **112 train est dans l'intervalle 100–199. Le seuil de 200 n'est pas atteint. Arrêt en attente du choix utilisateur : exploratoire avec seuil abaissé explicitement, ou arrêt de 1.01.** Les fichiers sont conservés comme tentative figée, `training_approved=false`. Leur présence n'autorise pas l'étape 3 ou l'entraînement.

## Provenance et exclusions

[FAIT] Source : [LogChunks 1.0.0](https://zenodo.org/records/3632351), [archive directe](https://zenodo.org/records/3632351/files/LogChunks.zip?download=1), SHA256 `fa2e3d10fc700cfe06b92b286741666a6389b46548356da9f0679c0d89be7fa8`. Les annotations viennent des XML de la source. Seules les fins de ligne sont normalisées : CRLF→LF et CR→LF. Aucun rapprochement approximatif de citation.

| Motif d'exclusion | Nombre compté |
| --- | ---: |
| Passage non aligné | 270 |
| Passage à occurrences multiples | 21 |
| Checkout sans SHA complet explicite et univoque | 310 |
| Commit non confirmé par le contrôle indépendant utilisé | 39 |
| Passage annoté supérieur au budget de 12 000 caractères | 3 |
| Quasi-doublon de log et de passage avant partition | 1 |
| Total exclu | 644 |
| Conservé | 153 |
| Source totale | 797 |

[FAIT] Les 310 checkouts non épinglables directement comprennent 307 `FETCH_HEAD` et 3 tags. Ni une référence PR actuelle ni un tag actuel ne sont utilisés pour inventer un SHA historique. Les deux sondes de disponibilité effectuées sur le build 303140404, API Travis `.org` et `.com`, ont répondu 404 ; cela ne prouve pas l'indisponibilité de toutes les anciennes métadonnées Travis.

[FAIT] 196 logs portent un SHA complet explicite dans le bloc `git.checkout`, pour 192 couples dépôt/SHA. Le dépôt du checkout est contrôlé. Les 192 vérifications publiques GitHub sont enregistrées : 153 couples confirmés, correspondant à 157 logs avant déduplication et budget. La vérification compare le SHA demandé au SHA de la première ligne de l'en-tête de commit retourné par GitHub ; seuls les 80 premiers octets sont lus, sans utiliser les changements comme labels.

[FAIT] Les 39 couples non confirmés : 32 en-têtes ne donnant pas le SHA demandé, 5 réponses 404, 1 réponse 503 et 1 réponse 504. Ils correspondent ici à 39 logs exclus. Les réponses transitoires ne sont pas masquées par des relances. Les URLs, horodatages, destinations finales et résultats sont dans `commit-verification.json` ; aucun token utilisé.

[INCONNU] Un en-tête différent ne prouve pas que le commit est invalide ou inexistant. Ce contrôle conservateur ne confirme pas certains commits et peut notamment exclure des commits de fusion valides. La cause de chaque divergence n'est pas établie. Les fichiers ne contiennent que les commits confirmés par cette méthode. Une éventuelle autre procédure de récupération devra être décidée explicitement ; elle n'a pas été appliquée après partition pour augmenter les comptes.

[FAIT] Le contrôle confirme la concordance entre le checkout enregistré et un commit public accessible. Il ne reproduit pas le build et ne vérifie pas un environnement CI historique complet. Les SHA d'outillage ou de sous-modules ne sont jamais utilisés comme commit du projet. Les exclusions individuelles restent dans `exclusions.json`.

## Déduplication et partition

[FAIT] Avant toute partition : hash SHA256 du log complet normalisé ; détection des quasi-doublons par ensembles de 5 tokens après retrait ANSI pour la comparaison uniquement. Critère figé : Jaccard(log) ≥0,95 ET Jaccard(passage) ≥0,90. Représentant par ordre du hash de log puis du chemin. Les fenêtres strictement identiques sont également dédoublonnées avant partition. Les logs de l'entrée conservent leurs caractères ANSI : le retrait ANSI ne concerne que le calcul de similarité.

[FAIT] Un quasi-doublon a été exclu ; aucun doublon strict supplémentaire retenu. Projets triés puis mélangés par `random.Random(42)` ; 70 % des projets en train, 15 % en val, reste en test, arrondis par plancher. Aucun ajustement du découpage pour atteindre un volume train. Les projets et comptes individuels sont dans `construction-summary.json` et le tableau ci-dessous.

[FAIT] Contrôle indépendant des fichiers construits : 153 lignes vérifiées ; hash de contenu, commit confirmé, licence, partition, bornes du span, égalité exacte de la citation, occurrence unique et absence de famille. Aucun doublon d'ID ou de fenêtre ; aucun dépôt commun entre partitions. Aucune paire de quasi-doublons inter-partitions au seuil fixé, ni sur les logs complets ni sur les fenêtres d'entrée.

[FAIT] Six paires inter-partitions partagent exactement un passage annoté tout en ayant des logs différents, dont des paires train/test. Elles sont listées par IDs dans `validation-corpus.json` et par chemins dans `leakage-audit.json`. Elles ne sont pas retirées après partition. Aucun contenu de log test détecté comme doublon train selon les contrôles appliqués.

[INTERPRÉTATION] Une formule d'erreur identique n'établit pas, à elle seule, une fuite de log. Elle peut néanmoins rendre l'extraction plus facile. L'audit à un seuil de similarité fixé ne démontre pas l'absence de toute fuite sémantique. Le test ne doit servir à aucun réglage de consigne, fenêtre ou hyperparamètre.

## Fenêtres, format et limites

[FAIT] Fenêtre déterministe de 12 000 caractères Unicode maximum. Le début est tiré par hash (seed 42 et hash du log) parmi les positions qui conservent entièrement l'annotation. Le passage n'est pas systématiquement centré. Aucune marque autour de la cible, aucun keyword ou catégorie structurelle dans l'entrée. La fenêtre s'appuie sur l'annotation pour la curation ; le générateur de fenêtres n'est donc pas un prétraitement applicable tel quel à un log inconnu en production.

[FAIT] Les 153 entrées ont ici exactement 12 000 caractères de log, et sont toutes tronquées par rapport au log complet. Les marges retirées, longueurs, offsets et positions relatives sont documentés pour chaque cas dans `examples-audit.json`. Le texte annoté est conservé intégralement. Aucun passage de plus de 12 000 caractères n'a été tronqué : les trois cas concernés sont exclus.

| Décile de début du passage dans l'entrée | Nombre compté |
| --- | ---: |
| [0 %,10 %) | 3 |
| [10 %,20 %) | 10 |
| [20 %,30 %) | 11 |
| [30 %,40 %) | 4 |
| [40 %,50 %) | 3 |
| [50 %,60 %) | 6 |
| [60 %,70 %) | 13 |
| [70 %,80 %) | 16 |
| [80 %,90 %) | 18 |
| [90 %,100 %) | 69 |

[FAIT] **Biais résiduel visible : 69/153 débuts sont dans le dernier décile.** Les contraintes de conservation du passage et la fin du log limitent les positions possibles. Aucun réglage n'a été fait après ce constat. On ne prétend pas à une absence de signal de position. Un extracteur de fin de log devra être inclus parmi les comparateurs si la suite est autorisée.

[INCONNU] Le nombre de tokens des prompts avec les gabarits Llama et Qwen n'est pas mesuré. Un budget de 12 000 caractères ne garantit pas une longueur de contexte admissible. Ces mesures restent obligatoires avant une exécution de modèle ; aucun tokenizer ou modèle téléchargé à cette étape.

[FAIT] Chaque ligne contient `id`, `source`, `project`, `commit_sha`, `license`, `partition`, `input`, `target`. L'ID est le SHA256 de l'entrée JSON canonique. `target.status=ok`, span `[start,end)` en caractères Unicode, citation exacte ; **aucun `failure_family`**. Convention de référence : `LOG-001` désigne le champ `input.log`. Les cibles ne contiennent pas d'explication causale inventée. Les données et leurs SHA256 sont dans `data/1_01/manifest.json`.

[FAIT] Aucun cas d'abstention créé. Les 291 exclusions d'alignement ne sont pas des abstentions. Un log d'un autre projet qui contient sa propre erreur ne constitue pas automatiquement une entrée hors sujet pour un extracteur général : le protocole de futurs tests synthétiques devra garantir le caractère hors tâche, les signaler et les exclure du train.

[INTERPRÉTATION] Autres limites : petit test (21 exemples/8 projets), corrélation intra-projet, sélection par disponibilité des commits, benchmark Travis historique et contamination possible dans le pré-entraînement. Aucune conclusion sur un modèle n'est permise par cette construction.

## Arrêt de 1.04

[FAIT] Décision utilisateur appliquée : **« aucune source admissible (licence ou cible manquante) »**. Aucun FlakeFlagger binaire, IDoFT, FlakyCat ou iDFlakies utilisé pour construire du train. Deux brouillons de demandes de licence sont dans `brouillons-demandes-licence-104.md`, sans envoi. Workflow Failure reste interdit dans le train ; aucune nouvelle licence établie à cette étape et aucun usage en évaluation.

## Reproduction

[FAIT] Construction reproductible hors réseau à partir de l'archive et du registre figé des vérifications de commits. Choisir deux dossiers nouveaux ; ne pas écraser `data/1_01` :

```powershell
New-Item -ItemType Directory -Path artifacts/logchunks-reproduction -ErrorAction Stop
Copy-Item -LiteralPath artifacts/finetuning-101-104-step2-20261013/protocole-construction.md -Destination artifacts/logchunks-reproduction/protocole-construction.md
python -m training_kaggle.build_logchunks_extraction --archive artifacts/finetuning-101-104-step1-20261013/supplement-v2/LogChunks.zip --artifacts artifacts/logchunks-reproduction --data data/logchunks-reproduction --verification-cache artifacts/finetuning-101-104-step2-20261013/commit-verification.json
python -m training_kaggle.validate_logchunks_extraction --data data/logchunks-reproduction --artifacts artifacts/logchunks-reproduction
```

[FAIT] Les trois JSONL doivent retrouver les empreintes du corpus livré. Les résultats réseau et leurs dates restent ceux du registre utilisé ; cette reproduction n'est pas une nouvelle vérification d'accessibilité GitHub. Le premier run a utilisé Python déjà installé, bibliothèque standard uniquement. Aucun paquet installé.

[FAIT] Protocole SHA256 : `b88168163ba31102d3d5d778d65e7af6f09fe004cbc1a199453696b8e3ffa692`. Le manifeste d'artefacts référence les scripts, diagnostics, rapport et données. Aucun fichier préexistant de l'application ni aucun profil protégé modifié. Aucun entraînement. **Arrêt pour décision sur les 112 train.**

## Répartition par projet

[FAIT] Tableau généré à partir des lignes construites, sans estimation.

| Projet | Partition | Exemples |
| --- | --- | ---: |
| Atom/atom | train | 6 |
| BurntSushi/ripgrep | test | 2 |
| FreeCodeCamp/freecodecamp | val | 2 |
| LightTable/LightTable | train | 4 |
| ReactiveX/RxJava | train | 1 |
| SwiftyJSON/SwiftyJSON | val | 1 |
| angular/angular | test | 3 |
| bcit-ci/CodeIgniter | test | 1 |
| cmusatyalab/openface | test | 5 |
| composer/composer | train | 3 |
| cplusplus/draft | train | 7 |
| dkhamsing/open-source-ios-apps | train | 5 |
| emacs-tw/awesome-emacs | train | 3 |
| ethereum/go-ethereum | train | 4 |
| google/material-design-icons | test | 3 |
| google/web-starter-kit | test | 3 |
| iluwatar/java-design-patterns | train | 2 |
| jekyll/jekyll | test | 3 |
| jgm/pandoc | train | 5 |
| jgthms/bulma | train | 1 |
| jlord/git-it-electron | train | 1 |
| junegunn/vim-plug | train | 3 |
| koalaman/shellcheck | train | 5 |
| major/MySQLTuner-perl | train | 1 |
| mhinz/vim-galore | train | 6 |
| neovim/neovim | train | 3 |
| pester/Pester | train | 2 |
| php/php-src | val | 3 |
| powershell/PowerShell | train | 4 |
| processone/ejabberd | train | 5 |
| purcell/emacs.d | train | 7 |
| purescript/purescript | train | 3 |
| rabbitmq/rabbitmq-server | train | 2 |
| rails/rails | train | 3 |
| redox-os/redox | val | 4 |
| rstudio/shiny | train | 7 |
| sjdy521/Mojo-Webqq | val | 7 |
| soulmachine/leetcode | train | 6 |
| square/retrofit | train | 1 |
| technomancy/leiningen | train | 4 |
| twbs/bootstrap | test | 1 |
| twitter/AnomalyDetection | train | 3 |
| twitter/finagle | train | 3 |
| vim/vim | val | 3 |
| vinta/awesome-python | train | 1 |
| vsouza/awesome-ios | train | 1 |

[FAIT] Reproduction hors reseau executee : les SHA256 des trois JSONL sont identiques aux fichiers livres. Validation de la copie reproduite : 153 lignes conformes, aucun doublon de fenetre ou quasi-doublon inter-partitions au seuil fixe. Le controle des destinations GitHub canoniques, insensible a la casse, ne trouve aucun depot commun entre partitions.
