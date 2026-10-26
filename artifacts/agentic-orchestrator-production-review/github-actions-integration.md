# Intégration GitHub Actions

Le connecteur actuel est public, en lecture seule et borné : GET uniquement,
redirections strictes, 32 appels, délai global 90 s, logs 128 KiB, archives
1 MiB, pagination et validation des jobs/commits. Les rapports JUnit sont
acceptés seulement si leur archive correspond exactement au run et au SHA.

Le pilote réel documenté dans la démonstration a pu importer les métadonnées
du dépôt, du run, du commit et du job. Les logs ont répondu HTTP 403 et aucun
JUnit n'était publié. La cause de l'échec réel reste inconnue.

Pour la production : installer une GitHub App avec permissions minimales de
lecture (`Actions`, `Contents`, `Checks` selon les preuves demandées), générer
des jetons d'installation temporaires hors base de données et valider les
webhooks par signature. Conserver l'identité
`installation_id + repository_id + run_id + run_attempt`. L'implémentation
actuelle a une clé d'unicité par connexion/run/tentative ; elle devra être
réévaluée lors de l'ajout des installations. La réponse 403 reste un refus,
pas un log vide. Aucun appel de modification de pipeline n'est prévu.
