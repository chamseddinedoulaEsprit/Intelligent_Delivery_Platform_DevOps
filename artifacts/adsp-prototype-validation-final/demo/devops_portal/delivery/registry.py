"""Closed routing policy. This registry never invokes models or commands."""
from dataclasses import dataclass
from model_workflow.selected_portfolio import TITLES


@dataclass(frozen=True)
class AnalyzerSpec:
    identifier: str
    objective: str
    event: str
    artifacts: tuple
    fields: tuple
    engine: str
    limit: str


OBJECTIVES = {
    'developer': 'Débloquer le développeur',
    'investigation': 'Guider une investigation sûre',
    'security': 'Vérifier les changements avant livraison',
    'delivery': 'Comprendre et améliorer les livraisons',
}
# fields describes the payload accepted from an evidence package, never an executable.
SPECS = {s.identifier: s for s in [
    AnalyzerSpec('1.01', 'developer', 'job_failed', ('JOB_LOG',), ('log', 'job_context'), 'TF-IDF / règles', 'Suggestion de passage · F1 val 0,507 / CV 0,250.'),
    AnalyzerSpec('1.02', 'developer', 'commit_created', ('GIT_DIFF_STATS',), ('additions', 'deletions', 'num_parents', 'is_merge', 'message_length', 'trigger_hour', 'trigger_weekday', 'previous_failures', 'previous_runs'), 'Modèle classique', 'Exploratoire · AP 0,524 contre 0,730 pour l’historique.'),
    AnalyzerSpec('1.04', 'developer', 'tests_completed', ('TEST_EXECUTIONS',), ('test_attempts', 'decision_at', 'synthetic'), 'Règles de reruns', 'Trois reruns comparables minimum ; causes non confirmées.'),
    AnalyzerSpec('1.07', 'developer', 'job_failed', ('JOB_LOG', 'INCIDENT_HISTORY'), ('documents', 'query_text', 'decision_at'), 'Recherche / profil configuré', 'Similarité ≠ applicabilité d’une résolution.'),
    AnalyzerSpec('2.01', 'investigation', 'intervention_proposed', ('ACTION_PROPOSAL',), ('action', 'checks', 'decision_at'), 'Politique', 'Admissibilité consultative ; aucune exécution.'),
    AnalyzerSpec('2.02', 'investigation', 'job_failed', ('OBSERVATIONS',), ('observations', 'hypotheses', 'decision_at'), 'Faits + explication', 'Hypothèses uniquement, avec preuves.'),
    AnalyzerSpec('2.03', 'investigation', 'job_failed', ('JOB_LOG', 'COMPONENT_MAP'), ('logs', 'components', 'decision_at'), 'Signatures / profil configuré', 'Localisation proposée, causalité non établie.'),
    AnalyzerSpec('2.08', 'investigation', 'intervention_proposed', ('ACTION_PROPOSAL', 'ACTION_POLICY'), ('candidates', 'policy', 'decision_at'), 'Politique / classement', 'Efficacité des actions non démontrée.'),
    AnalyzerSpec('3.03', 'security', 'commit_created', ('DEPENDENCY_MANIFEST',), ('manifest_type', 'manifest_text', 'packages', 'roots', 'dependencies'), 'OSV / règles', 'Scan partiel possible ; aucun résultat ≠ sécurité garantie.'),
    AnalyzerSpec('3.04', 'security', 'release_requested', ('EXPECTED_CONFIG', 'OBSERVED_CONFIG'), ('expected_config', 'current_config', 'reference_version', 'approved_changes'), 'Diff structuré', 'Un écart ne prouve pas une violation.'),
    AnalyzerSpec('3.05', 'security', 'commit_created', ('IAC_RESOURCES',), ('iac_resources', 'decision_at'), 'Règles / profil configuré', 'Périmètre des types de ressources explicite.'),
    AnalyzerSpec('3.06', 'security', 'tests_completed', ('GIT_DIFF', 'COVERAGE_REPORT'), (), 'Diff + couverture', 'Connecteur sécurisé de couverture vers 8005 à valider ; aucun chemin client transmis.'),
    AnalyzerSpec('4.02', 'delivery', 'pipeline_completed', ('PIPELINE_STATES',), ('pipeline_graph', 'decision_at'), 'Graphe', 'Atteignabilité ≠ probabilité d’échec.'),
    AnalyzerSpec('4.03', 'delivery', 'pipeline_completed', ('METRIC_SERIES',), ('context', 'history', 'observed_value', 'minimum_delta', 'decision_at'), 'Statistiques / profil configuré', 'Anomalie ≠ incident confirmé.'),
    AnalyzerSpec('4.04', 'delivery', 'pipeline_completed', ('PIPELINE_HISTORY',), ('runs', 'period_start', 'period_end', 'decision_at'), 'Agrégations / profil configuré', 'Statistiques descriptives ; annulations séparées.'),
    AnalyzerSpec('4.09', 'delivery', 'pipeline_completed', ('WORKFLOW_DEFINITION', 'JOB_TIMINGS'), ('workflow_yaml', 'duration_statistics', 'metadata'), 'DAG + explication', 'Durées mesurées ; parallélisme théorique, gains hypothétiques.'),
]}
ARTIFACT_TYPES = sorted({a for s in SPECS.values() for a in s.artifacts} | {'PIPELINE_MANIFEST', 'CI_TEST_REPORT'})
EVENT_TYPES = sorted({s.event for s in SPECS.values()} | {'evidence_added'})


def title(identifier):
    return TITLES[identifier]
