"""Presentation metadata for the sixteen selected capabilities; never analysis results."""
from django.conf import settings


IDEAS = {
    '1.01': ('Repérer rapidement les lignes les plus utiles dans un journal CI en échec.',
             'Classement textuel TF-IDF et règles, puis vérification exacte des lignes citées.',
             'Un passage décisif proposé avec ses numéros de lignes, sans diagnostic automatique.'),
    '1.02': ('Estimer avant exécution si les caractéristiques connues du commit ressemblent à des échecs historiques.',
             'Variables de commit et d’historique traitées par le modèle classique configuré.',
             'Un score de risque exploratoire qui ne peut ni bloquer ni autoriser le pipeline.'),
    '1.04': ('Détecter un test dont les résultats se contredisent dans des relances comparables.',
             'Agrégation des tentatives et règles statistiques sur le même test, commit et environnement.',
             'Un signal d’instabilité observée ; la cause du caractère flaky reste à confirmer.'),
    '1.07': ('Retrouver des incidents passés ressemblant au problème observé.',
             'Recherche textuelle ou vectorielle sur les journaux et l’historique d’incidents.',
             'Une liste d’incidents similaires et de résolutions passées, sans garantir leur applicabilité.'),
    '2.01': ('Évaluer si une proposition d’intervention respecte les contrôles de sécurité.',
             'Moteur de politique et score de risque sur des actions explicitement décrites.',
             'Une décision consultative autorisé, avertissement ou bloqué ; aucune action exécutée.'),
    '2.02': ('Formuler des hypothèses expliquant un échec à partir d’observations vérifiables.',
             'Assemblage de faits, règles et explication bornée par le profil Investigation.',
             'Des hypothèses citées avec leurs limites, jamais une cause présentée comme certaine.'),
    '2.03': ('Réduire la zone de recherche vers des composants ou fichiers plausibles.',
             'Signatures de panne, carte des composants et classement heuristique.',
             'Des emplacements candidats à examiner ; la causalité doit être vérifiée humainement.'),
    '2.08': ('Classer plusieurs remédiations déjà proposées et admissibles.',
             'Filtrage par politique, classement déterministe et conseil borné du profil Investigation.',
             'Un ordre de revue des propositions, sans prédiction garantie d’efficacité.'),
    '3.03': ('Identifier des versions de dépendances associées à des vulnérabilités connues.',
             'Parseur de manifeste, correspondance exacte de versions et observations OSV traçables.',
             'Des constats datés et leur provenance ; une absence de résultat ne garantit pas la sécurité.'),
    '3.04': ('Comparer la configuration attendue à la configuration réellement observée.',
             'Normalisation JSON ou YAML et différence structurelle déterministe.',
             'Une liste précise des écarts ; un écart seul ne prouve pas une modification interdite.'),
    '3.05': ('Détecter des ressources Infrastructure as Code contraires aux règles déclarées.',
             'Règles IaC bornées et conseil du profil Security sur les constats produits.',
             'Des mauvaises configurations candidates avec le type de ressource concerné.'),
    '3.06': ('Relier les lignes modifiées aux informations de couverture disponibles.',
             'Analyse déterministe du diff Git et du rapport de couverture.',
             'Les changements insuffisamment couverts ; le connecteur réel doit rester autorisé et borné.'),
    '4.02': ('Montrer quels pipelines peuvent être affectés par l’échec d’un service amont.',
             'Parcours d’un graphe typé de dépendances et séparation des blocages certains des impacts possibles.',
             'Un ensemble de pipelines atteignables, sans probabilité d’échec inventée.'),
    '4.03': ('Signaler une durée ou une métrique inhabituelle par rapport à des exécutions comparables.',
             'Statistiques robustes, notamment médiane et MAD, avec contexte et seuil explicites.',
             'Un signal d’anomalie à examiner ; ce signal ne confirme pas un incident.'),
    '4.04': ('Décrire les tendances de réussite, échec, annulation et durée des pipelines.',
             'Déduplication et agrégations descriptives sur un historique borné.',
             'Des indicateurs de comportement CI/CD ; aucune relation causale n’est déduite.'),
    '4.09': ('Calculer les étapes qui déterminent la durée totale du workflow.',
             'Analyse du DAG, dépendances et durées observées par algorithme de chemin critique.',
             'Le chemin critique et des scénarios théoriques de parallélisation, sans gain garanti.'),
}


def idea_explanation(identifier, role, engine):
    purpose, method, output = IDEAS[identifier]
    model = getattr(settings, 'IDP_BO_MODELS', {}).get(role, '')
    return {'purpose': purpose, 'method': method, 'output': output,
            'role': role, 'engine': engine, 'model': model}
