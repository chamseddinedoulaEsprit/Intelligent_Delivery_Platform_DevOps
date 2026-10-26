# Nettoyage des téléchargements redondants — 13 octobre 2026

[FAIT] Demande utilisateur : libérer les fichiers devenus inutiles après validation et copie des LLM. Le nettoyage a été limité aux doublons prouvés, sans supprimer les preuves des expériences.

[FAIT] Suppression de 14 fichiers, total 9 989 115 488 octets (9,99 Go décimaux, environ 9,30 Gio) : 13 fragments de téléchargement des profils 1.07, 3.05 et 4.03, et une copie ancienne de Qwen de base v3 strictement identique à la copie v5 conservée.

[FAIT] Avant suppression : SHA256 des quatre GGUF complets comparés aux empreintes connues. Chaque fragment a été comparé par SHA256 à la plage exacte du GGUF complet conservé. Les empreintes de tous les fichiers à supprimer et à conserver ont été revérifiées avec PowerShell avant le premier retrait. Les chemins absolus ont été contrôlés à l'intérieur du dépôt. Suppression individuelle par Remove-Item -LiteralPath, sans suppression récursive.

[FAIT] Après suppression : aucun des 14 fichiers à retirer n'existe encore ; les quatre GGUF canoniques existent avec leurs tailles attendues. Espace libre du volume augmenté de 9 989 787 648 octets entre les mesures, valeur pouvant inclure l'activité concurrente du système.

[FAIT] Conservés : quatre GGUF nécessaires aux réimports/consolidations, adaptateurs, données, environnements Python, code, fichiers de configuration, protocoles, manifestes, sorties brutes, générations et journaux des anciennes tentatives. Aucun changement aux profils ni aux modèles installés dans Ollama. Aucun modèle généré ou entraîné pour ce nettoyage.

[FAIT] L'appel du fichier .ps1 a été refusé par la politique d'exécution PowerShell avant toute exécution. Le nettoyage a ensuite été effectué avec des commandes natives PowerShell ; la politique d'exécution n'a pas été modifiée. L'affichage de synthèse initial a projeté incorrectement le dictionnaire en propriétés nulles ; le reçu JSON complet a ensuite été relu et contrôlé, confirmant les comptes ci-dessus.

[FAIT] Traçabilité : plan.json et plan.sha256 décrivent les candidats vérifiés avant suppression ; deletions.jsonl enregistre chaque retrait ; applied.json contient le bilan effectivement exécuté. Les anciens manifestes sont conservés : les chemins des doublons retirés sont désormais documentés par ces reçus, sans modification des empreintes historiques.

[INTERPRÉTATION] Le grand nombre de fichiers restants provient notamment des sources et reproductions Defects4J. Leur retrait demanderait un choix d'archivage distinct ; ils n'ont pas été considérés comme inutiles automatiquement.
