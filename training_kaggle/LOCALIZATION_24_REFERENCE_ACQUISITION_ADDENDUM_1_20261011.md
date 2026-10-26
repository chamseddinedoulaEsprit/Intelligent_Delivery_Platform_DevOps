# Addendum — acquisition des references Defects4J des 24 cas

Date: 2026-10-11 (Africa/Tunis).

[FAIT] Cet addendum autorise et decrit une acquisition de references uniquement, apres le gel verifie des 24 generations (`generations.jsonl` SHA256 `cd32c96f9469388f8de2ea7a344bdbde17eb37490d1db1c1a45a239ca56462f1`). Il ne lance aucun modele, ne modifie pas le protocole d'inference, ne regenere aucune sortie et ne calcule aucune metrique.

## Source gelee

- Depot source : `https://github.com/rjust/defects4j`
- Revision exacte : `8c16da8230843cdc918eaf4ddb449637f02b83c6`
- Uniquement les 24 fichiers `framework/projects/<project>/patches/<bug>.src.patch` enumeres dans le jeu gele Compress-22/25/16/15/19/13/10/37, Jsoup-91/85/84/53/43/46/67/17 et Time-22/23/27/15/16/25/19/24.
- Verifier que le commit resolu correspond exactement a la revision demandee. En cas d'absence de commit, de patch ou de revision concordante, consigner l'echec, ne pas substituer une autre revision et ne pas calculer les scores.

## Sorties permises de cette acquisition

1. Copier les patchs bruts dans une archive de references separee, sans modifier les entrees ou les sorties d'inference.
2. Produire un `targets.jsonl` separe contenant l'identifiant d'incident, le chemin amont, le SHA256 du patch et les chemins de fichiers SOURCE modifies extraits des en-tetes diff. Les fichiers de test ne sont pas des cibles de localisation.
3. Produire un manifeste avec revision demandee/resolue, effectifs trouves/manquants, taille et empreintes de chaque fichier. L'archive reste distincte des exemples d'entree utilisateur.

## Interdictions et sequence apres acquisition

[FAIT] Cette campagne ne charge ni entree de generation pour evaluer le modele, ni poids, ni adaptateur; elle ne calcule aucun score. Les patchs restent des labels faibles de chevauchement, jamais des preuves de causalite.

[FAIT] Une fois l'archive et ses empreintes verifiees, l'etape suivante sera l'audit pre-score cible/chemin/nom/position/longueur des extraits. Les fichiers de patch ne seront ouverts pour calcul de metriques qu'apres cet audit. Toute fuite structurelle sera documentee sans retirer de cas.

[FAIT] Apres audit seulement, calculer la presence/absence de la cible dans le pool, l'effectif evaluable et les scores/baselines selon les seuils et la regle de decision deja figes. Ne pas reexecuter ni reparer les generations.

## Environnement

[FAIT] Le WSL local a renvoye `Wsl/Service/CreateInstance/E_ACCESSDENIED`; le depot local ne possede pas les patchs pour ces 24 IDs. La recuperation est donc preparee comme notebook Kaggle CPU prive avec internet, sans GPU ni dataset d'entree attache. Cette execution n'est pas une seconde evaluation de modele.
