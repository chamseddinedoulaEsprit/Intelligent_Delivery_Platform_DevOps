# BO3 — Réduire les échecs de déploiement évitables

[Cadre et protocole commun](README.md). Les contrôles connus peuvent bloquer selon une politique explicite ; une prédiction probabiliste exige un historique étiqueté. Les exemples proposés ci-dessous ne sont pas des résultats mesurés.

## 3.01 — Pre-Flight Deployment Risk Scoring — sélectionnée

1. **Problème / utilisateur.** Le release manager doit repérer un déploiement risqué avant son exécution et savoir quelles vérifications restent nécessaires.
2. **Entrées / instant.** Après build et tests, juste avant déploiement : artefact exact, diff, couverture reçue, dépendances, configuration, environnement cible et historique antérieur.
3. **Cible / sortie.** Définir séparément échec de l’opération de déploiement et incident attribué à la release dans une fenêtre H après exposition. Le contrat actuel entraîne `post_deploy_incident`. H, exposition minimale et attribution doivent être validés par l’équipe.
4. **Tâche.** Classification supervisée calibrée + contrôles déterministes ; un score de checklist n’est pas une probabilité.
5. **Algorithmes.** Taux historique par type de release, régression logistique existante, puis arbres boostés si justifiés. Afficher aussi les contrôles non satisfaits.
6. **Features.** Churn, résultats des tests déjà terminés, couverture des lignes modifiées, dérive de configuration, incidents antérieurs, modifications de schéma/dépendance.
7. **Collecte / apprentissage.** Joindre release, image, environnement, heure réelle d’exposition et incidents revus. Une release non déployée n’est pas un exemple négatif de bon fonctionnement.
8. **Exemple proposé.** Artefact avec tests réussis mais drift non approuvé → revue de configuration ; pas de pourcentage inventé. Le drift peut suffire à un gate déterministe selon politique.
9. **Métriques.** PR-AUC, rappel à budget de blocages, calibration, coût des faux blocages. Métier : incidents par release exposée, retards ajoutés et échecs évités dans un protocole comparatif.
10. **Intégration.** Check pré-déploiement en shadow puis consultatif ; release manager approuve les exceptions. Les gates obligatoires restent indépendants du score ML.
11. **Difficulté.** Moyenne pour baseline ; élevée pour attribution et évaluation d’impact.
12. **Données.** Faible : contrat présent, sans historique de releases exposées et incidents mûrs validés.
13. **Risques.** Santé après déploiement incluse en feature, incidents futurs dans agrégats, plusieurs releases simultanées, biais des déploiements bloqués. Split chronologique par release/artefact et embargo adapté à H.
14. **Dépendances / recouvrement.** Utilise 3.02–3.06 et 3.12. 1.02 cible l’échec de pipeline à un instant antérieur ; les deux peuvent partager des features mais doivent garder des labels et protocoles distincts.
15. **MVP / composant.** Oui pour checklist et collecte shadow ; modèle indépendant si données mûres. Ne pas annoncer la prédiction validée aujourd’hui.
16. **Test minimal / état.** `needs_training_data`, contrôles d’entraînement testés. Proposer releases avec succès, incident attribué, absence d’exposition et fenêtre incomplète ; vérifier les règles d’éligibilité avant fitting.
17. **Preuve de réussite.** Signal anticipatif utile au-delà des gates existants sur releases ultérieures, calibration et coût de blocage documentés, puis réduction d’incidents dans un pilote adapté.

## 3.02 — Module-Level Defect Prediction — sélectionnée

1. **Problème / utilisateur.** Orienter revue de code et tests vers les modules modifiés les plus susceptibles de comporter un défaut.
2. **Entrées / instant.** Au snapshot de PR ou après tests selon contrat : modules modifiés, métriques statiques et historique antérieur. La couverture n’est disponible qu’après son exécution.
3. **Cible / sortie.** Défaut confirmé et attribué à un module-change dans un horizon d’observation défini ; classement des modules à inspecter. Un ticket non lié de manière fiable ne constitue pas un label certain.
4. **Tâche.** Classification binaire par module et ranking pour allocation d’effort.
5. **Algorithmes.** Churn/récence comme baseline, logistique déjà entraînable, puis arbres boostés ; comparer à la sélection par taille seule.
6. **Features.** Churn du module, complexité delta, défauts antérieurs, lignes exécutables modifiées non couvertes, dépendances touchées.
7. **Collecte / apprentissage.** Historique Git, PR, tickets confirmés et corrections revues ; rapprochements automatiques seulement comme labels faibles. Conserver provenance et confiance de l’attribution.
8. **Exemple proposé.** Modules `vote` et `worker` modifiés → classement de priorité de revue avec facteurs connus ; ne pas conclure qu’un module classé premier contient effectivement un défaut.
9. **Métriques.** PR-AUC, recall@k, défauts trouvés à budget de lignes inspectées, calibration. Métier : défauts interceptés par heure de revue et charge de test ajoutée.
10. **Intégration.** Annotation PR et plan de test ; mainteneur choisit la revue, sans traiter le score comme preuve de faute individuelle.
11. **Difficulté.** Moyenne pour modèle ; élevée pour labels et généralisation interprojets.
12. **Données.** Faible : contrat et dépôt disponibles, pas de table module–changement–défaut vérifiée.
13. **Risques.** Taille du module confondue avec exposition, chemins renommés, futurs bugfixes dans features, biais d’inspection. Tous les modules d’une même release/PR et ses dérivés sont groupés ; test ultérieur et éventuellement dépôt réservé.
14. **Dépendances / recouvrement.** 3.06 mesure couverture manquante ; 3.02 prédit un défaut ; 2.03 localise après symptômes. Partage de mapping modules, sorties distinctes.
15. **MVP / composant.** Oui en ranking descriptif de revue ; modèle indépendant à tester si attribution des labels est crédible.
16. **Test minimal / état.** `needs_training_data`. Proposer un historique annoté avec modules sans exposition, renommages et labels tardifs ; benchmark contre churn seul.
17. **Preuve de réussite.** Plus de défauts confirmés trouvés au même budget d’inspection sur période réservée, sans fuite depuis les corrections futures.

## 3.03 — Dependency Vulnerability Gating — sélectionnée

1. **Problème / utilisateur.** Le responsable sécurité/release doit connaître les vulnérabilités applicables à l’artefact et appliquer une politique de livraison.
2. **Entrées / instant.** Après résolution/build, avant déploiement : SBOM ou lockfile et image exacts, avis de sécurité datés, contexte d’exposition, exceptions approuvées et politique versionnée.
3. **Cible / sortie.** Findings applicables, couverture/limites du scan, puis `allow`, `deny` ou `needs_review` selon politique. Absence de match connu n’est pas absence de vulnérabilité.
4. **Tâche.** Recherche de correspondances et système à règles ; pas besoin de classificateur ML pour détecter une CVE connue.
5. **Algorithmes.** Scanner éprouvé avec gestion des plages de versions et écosystèmes, puis gate explicite. [Trivy documente la détection et les sources de vulnérabilités](https://trivy.dev/docs/latest/scanner/vulnerability/).
6. **Features / critères.** Package/version/origine, plage affectée, correctif disponible, gravité, exploitabilité documentée, exposition et expiration d’exception ; ne pas réduire le risque au nombre de CVE.
7. **Collecte / apprentissage.** Conserver SBOM, digest, version du scanner et snapshot/date de sa base ; revue des faux positifs et exceptions. Pas d’entraînement initial.
8. **Exemple de fixture.** `fixture-package` 1.0 correspond à l’avis fictif `FIXTURE-001` → `review`. Ce n’est pas un scan réel ni une CVE réelle.
9. **Métriques.** Concordance sur corpus connu, couverture de SBOM/écosystèmes, faux blocages, fraîcheur et latence. Métier : releases non conformes empêchées et délai de traitement des exceptions.
10. **Intégration.** Job de scan puis politique explicite ; propriétaire sécurité valide les exceptions et le traitement d’un scan incomplet.
11. **Difficulté.** Moyenne pour intégration opérationnelle ; faible pour une simple correspondance de fixture.
12. **Données.** Faible dans le livrable pour SBOM/avis réels ; sources de build disponibles, collecte scanner à intégrer.
13. **Risques.** Plages de versions mal interprétées, backports, dépendances transitives manquantes, base périmée. Replay avec la base connue à t ; une évaluation rétrospective avec connaissances actuelles doit être annoncée séparément.
14. **Dépendances / recouvrement.** 2.09 applique la politique ; 3.01 peut utiliser les findings connus, sans remplacer le gate. Différent de 3.05 qui analyse la configuration IaC.
15. **MVP / composant.** Oui, scanner + règles ; composant de plateforme, aucun modèle indépendant nécessaire.
16. **Test minimal / état.** Prototype exact-version et contrôles de types/date exécutés ; il ne gère pas les ranges et n’effectue aucun scan. Proposer image vulnérable connue, image corrigée, exception expirée et scan incomplet via un vrai scanner.
17. **Preuve de réussite.** Artefact et base traçables, résultats attendus sur fixtures d’intégration connues, décisions conformes à la politique et absence de « succès » silencieux pour scan incomplet.

## 3.04 — Configuration Drift Detection — sélectionnée

1. **Problème / utilisateur.** Le SRE doit identifier les écarts entre configuration attendue et observée avant qu’ils ne provoquent une panne.
2. **Entrées / instant.** Avant déploiement puis périodiquement : référence Git/version, snapshot observé daté, environnement, schéma et chemins approuvés/ignorés.
3. **Cible / sortie.** Diff structural exact, statut d’approbation, contexte et preuve. La dangerosité du diff demande une politique ou une revue distincte.
4. **Tâche.** Contrôle déterministe, éventuellement anomalie historique secondaire.
5. **Algorithmes.** Normalisation propre à chaque ressource, comparaison structuralement typée, chemins JSON Pointer. Gérer champs volatils et collections selon leur sémantique.
6. **Features / critères.** Valeur, type, présence, chemin, version et contexte ; absent et null doivent rester distincts.
7. **Collecte / apprentissage.** Export GitOps/Compose/Kubernetes autorisé et références attendues signées/versionnées ; aucun entraînement initial, revue des exemptions.
8. **Exemple observé.** Pour Redis, attendu 0, observé 99 ; le diff est explicitement disponible. Le LLM peut mal le classifier alors que le contrôle structural conserve correctement la différence.
9. **Métriques.** Exactitude des diffs sur corpus de références, faux écarts par champ, délai de détection et fraîcheur. Métier : incidents de configuration évités et bruit de revue.
10. **Intégration.** Contrôle en lecture seule à la préflight et au monitoring ; approbation humaine ou politique pour la correction, jamais autosynchronisation implicite.
11. **Difficulté.** Faible pour JSON borné ; moyenne pour normalisation multi-environnements.
12. **Données.** Moyenne : snapshots et références du laboratoire disponibles ; collecteurs de production absents.
13. **Risques.** Comparer deux environnements différents, ignorer un chemin trop large, secrets dans diff, ordre de tableaux. Versionner règles de normalisation et vérifier leur comportement sur snapshots ultérieurs.
14. **Dépendances / recouvrement.** Produit preuve pour 1.01, 2.02, 2.03 et 3.01 ; ne prétend pas identifier la causalité à partir du seul écart.
15. **MVP / composant.** Oui, composant à règles prioritaire, aucun ML requis.
16. **Test minimal / état.** Prototype et tests exécutés : objets imbriqués/vides, slash/tilde, absence/null, booléen/nombre, tableaux atomiques. Tester ensuite les champs volatils et types réels de l’environnement cible.
17. **Preuve de réussite.** Tous les écarts du périmètre convenu sont correctement expliqués et les écarts attendus filtrés sans masquer les erreurs de configuration critiques.

## 3.05 — IaC Misconfiguration Detection — secours

1. **Problème / utilisateur.** Détecter une configuration d’infrastructure interdite ou risquée avant application.
2. **Entrées / instant.** À la PR puis sur plan rendu : IaC, modules résolus, variables connues, plan, règles et versions du scanner.
3. **Cible / sortie.** Findings par ressource/règle/ligne, sévérité de politique, preuves et champs inconnus ; déclaration et état réellement appliqué restent distincts.
4. **Tâche.** Analyse statique et règles ; NLP/LLM facultatif pour expliquer un finding.
5. **Algorithmes.** Intégrer un scanner tel que Checkov, enrichir de règles locales et tester les plans si disponibles. [Documentation Checkov](https://www.checkov.io/1.Welcome/Quick%20Start.html).
6. **Features / critères.** Ingress, chiffrement, droits IAM, stockage public, valeurs résolues, portée de la ressource et exceptions.
7. **Collecte / apprentissage.** Manifests et findings versionnés, corpus bon/mauvais minimal, revue sécurité ; pas d’entraînement pour appliquer les règles.
8. **Exemple de fixture.** `FIXTURE-PUBLIC-INGRESS` est importé dans le prototype. Il ne prouve pas que `main.tf` a réellement été scanné.
9. **Métriques.** Violations détectées/manquées par règle, faux positifs, règles couvertes, scan incomplet et temps CI. Métier : erreurs empêchées et charge d’exceptions.
10. **Intégration.** Annotation PR et gate selon politique ; l’équipe infra valide les exceptions et le contexte d’exposition.
11. **Difficulté.** Moyenne pour intégration et personnalisation.
12. **Données.** Faible pour scans IaC réels ; fixture de finding fournie uniquement.
13. **Risques.** Modules non résolus, variables inconnues, mauvais langage/version, règles hors contexte, scan déclaré complet abusivement. Corpus par version de règle et variantes de modules réservées.
14. **Dépendances / recouvrement.** 3.04 compare attendu/observé ; 3.05 juge une déclaration/plan ; 3.03 juge les dépendances. Partagent politique et audit.
15. **MVP / composant.** Oui, scanner et règles ; composant de plateforme.
16. **Test minimal / état.** Import de findings exécuté, scanner externe non exécuté. Proposer couples de manifests violation/correction, ressources ignorées et résolution incomplète ; conserver rapports bruts.
17. **Preuve de réussite.** Détection sur de vrais fichiers et plans du périmètre, erreurs de scanner visibles, et exceptions approuvées traçables.

## 3.12 — Rollback Readiness Score — secours

1. **Problème / utilisateur.** Le release manager doit vérifier qu’un retour arrière est réellement préparé avant exposition.
2. **Entrées / instant.** Avant release/action : artefact cible, procédure testée, schéma, dépendances, droits et critères de santé ; preuves datées du même contexte et non expirées.
3. **Cible / sortie.** `not_ready`, `unknown` ou `ready_for_human_review`, avec chaque contrôle. Une moyenne de cases cochées ne doit pas masquer une précondition critique absente.
4. **Tâche.** Checklist déterministe ; pas de prédiction de succès.
5. **Algorithmes.** Logique à trois valeurs : faux explicite → non prêt ; données incomplètes → inconnu ; tous contrôles valides → prêt pour revue.
6. **Features / critères.** Digest de l’image, procédure/version, compatibilité de données, droits, test de restauration et validité temporelle.
7. **Collecte / apprentissage.** Connecter registry, migrations, RBAC et résultats de répétition ; signer/référencer les preuves et leurs expirations. Aucun apprentissage initial.
8. **Exemple observé.** Le contrôleur peut documenter l’existence d’une image ; les autres préconditions restent inconnues. Cela ne suffit pas à déclarer un rollback prêt.
9. **Métriques.** Couverture des contrôles, faux « prêts », preuves périmées détectées et délai de préparation. Métier : releases sans retour préparé et restaurations effectivement vérifiées.
10. **Intégration.** Gate de readiness avant release, validation par propriétaire du service et des données ; recontrôle avant exécution réelle.
11. **Difficulté.** Faible pour logique ; moyenne pour collecte des preuves.
12. **Données.** Moyenne pour preuves partielles du labo, faible pour checklist complète de production.
13. **Risques.** Chaîne « false » considérée vraie, preuve d’un autre environnement, procédure expirée, sauvegarde non testée. Versionner contexte et tester chaque condition manquante/périmée.
14. **Dépendances / recouvrement.** 2.07 peut fournir une preuve de répétition ; 2.06 prédit une issue et reste distinct ; 2.04/2.09 utilisent la readiness.
15. **MVP / composant.** Oui, contrôle à règles prioritaire dès qu’une remédiation est envisagée.
16. **Test minimal / état.** Tests exécutés sur booléens stricts, absence de preuve, mauvais contexte, futur et expiration. Proposer ensuite une procédure réelle avec données et vérification du retour applicatif.
17. **Preuve de réussite.** Aucune précondition critique inconnue ou fausse ne produit « prêt » ; les preuves couvrent l’artefact exact et une répétition représentative quand requise.

## 3.06 — Test Coverage Gap Detection — secours

1. **Problème / utilisateur.** Montrer au développeur quelles parties exécutables de son changement ne sont pas couvertes par les tests exécutés.
2. **Entrées / instant.** Après tests : diff et couverture du même commit/artefact, mapping de chemins, lignes exécutables, éventuellement branches.
3. **Cible / sortie.** Ensemble des lignes/branches modifiées non couvertes et scope des tests. Une ligne couverte ne prouve pas la qualité des assertions.
4. **Tâche.** Jointure et différence d’ensembles déterministes ; ranking de priorité optionnel.
5. **Algorithmes.** `changed_executable_lines − covered_lines`, mapping des renommages, instrumentation de couverture adaptée au langage.
6. **Features / critères.** Ligne, fichier, statut exécutable, branche, SHA et test couvrant ; criticité du module si priorité affichée.
7. **Collecte / apprentissage.** Rapports LCOV/Cobertura/coverage équivalents, diff exact et contexte de test. Aucun label ML nécessaire pour constater une lacune.
8. **Exemple de fixture.** Lignes modifiées 4,5,6 ; lignes couvertes 4,6 → ligne 5 signalée. Ce résultat n’est pas une mesure de couverture du vrai dépôt.
9. **Métriques.** Exactitude du mapping, couverture des lignes/branches modifiées, artefacts manquants, faux écarts. Métier : défauts interceptés et effort de test ; tests de mutation possibles en complément.
10. **Intégration.** Annotation PR après job de couverture ; seuil décidé par l’équipe, revue des exceptions et fichiers générés.
11. **Difficulté.** Faible pour fichiers simples ; moyenne pour monorepo, renommages et plusieurs langages.
12. **Données.** Faible : pas de rapport réel complet de couverture lié aux changements fourni dans cet audit.
13. **Risques.** Mélange de commits, couverture absente assimilée à zéro, lignes non exécutables, code généré. Conserver un état `unknown` si l’artefact attendu manque ; valider sur versions réservées.
14. **Dépendances / recouvrement.** Alimente 3.01 et 3.02 ; mesurer une absence de couverture ne prédit pas qu’un défaut existe.
15. **MVP / composant.** Oui, composant à règles indépendant ; intégrer un collecteur avant usage réel.
16. **Test minimal / état.** Prototype de différence d’ensembles exécuté sur fixture ; identité de commit non vérifiée par cette fonction. Proposer fichiers renommés, lignes supprimées et couverture absente.
17. **Preuve de réussite.** Correspondance correcte avec le code exécuté, distinction données manquantes/non-couvertes, puis revue montrant que les lacunes orientent effectivement les tests.
