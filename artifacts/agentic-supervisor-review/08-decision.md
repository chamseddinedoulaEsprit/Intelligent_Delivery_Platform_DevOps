# Décision attendue

[FAIT] Prototype fonctionnel préparé et testé exclusivement dans la copie : 260 tests réussis, un ignoré. Aucun fichier du portail réel, moteur, authentification, runner ou serveur 8005 modifié. Les 642 empreintes protégées, dont SQLite, correspondent exactement à l'état initial.

[INTERPRÉTATION] La proposition est adaptée à la poursuite d'une démonstration locale, sous revue du diff et de la migration distincte. Elle n'est pas une qualification de production ni une preuve de performance des modèles.

## Points à décider avant activation

1. Valider les trois points d'intégration et les fichiers nouveaux du diff complet.
2. Valider séparément `supervisor 0001`, après sauvegarde et selon un protocole d'application approuvé.
3. Conserver l'assistance LLM désactivée par défaut. Son activation éventuelle exige `SUPERVISOR_LLM_ENABLED=True`, un modèle installé et une autorisation personnelle valide ; aucun pull automatique.
4. Accepter le plafond de 120 s de coordination : les jobs backend déjà demandés peuvent durer davantage et ne sont pas annulés automatiquement.
5. Traiter la réconciliation de l'ancienne analyse 4.03 dans une demande séparée ; ne pas la relancer.

## Limites explicites

- 3.06 reste indisponible faute de connecteur sûr ; la plateforme ne prétend pas disposer de seize moteurs vérifiés.
- Les preuves importées restent des assertions, les simulations restent étiquetées comme telles.
- La vérification indépendante de l'extrait 1.01 ne démontre pas la causalité ; les autres validations métier reposent sur les validateurs backend existants.
- Le conseil LLM propose seulement un ordre parmi les analyses admissibles ; aucune synthèse LLM libre ni exécution autonome. La synthèse finale reste déterministe et traçable.
- Ollama non confirmé lors de la consultation locale ; le mode déterministe fonctionne sans lui.
- Budget temporel vérifié aux frontières des appels, sans préemption dure d'une opération OS/SQLite bloquée.
- Le superviseur ne synchronise pas les résultats historiques : le contrôle explicite existant du portail reste nécessaire. Un résultat désynchronisé est signalé, jamais promu ou resoumis.
- Aucun benchmark de charge multi-utilisateur ni qualification multi-workers ; aucune promesse de production.

STOP après cette proposition. Ni application au portail, ni migration applicative, ni connecteur externe, ni phase suivante.
