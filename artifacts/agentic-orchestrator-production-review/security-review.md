# Sécurité et périmètre

Le changement ne touche ni le client CI, ni le backend 8005, ni le runner.
Il lit seulement les lignes déjà rattachées au pipeline autorisé. Les IDs
d'artefacts cités doivent appartenir à ce pipeline et redevenir admissibles
au moment de la synthèse. Les artefacts invalides restent consultables selon
les permissions existantes ; ils ne sont pas promus comme résultats admis.

Le connecteur existant limite les URL GitHub, les redirections, les tailles,
la pagination et l'extraction JUnit. Une revue de production doit encore
tester les jetons de GitHub App, les journaux, les données sensibles, les
archives adversariales, le comportement réseau et les injections de prompt
avec des données réelles contrôlées.

La nouvelle évaluation n'envoie aucun contenu à Ollama. Le texte libre des
analyseurs n'est pas certifié sémantiquement ; il reste présenté comme
interprétation à vérifier. Aucun résultat n'autorise l'exécution.
