"""Import existing DAG and collector. No recurrence or GitHub transport copied."""
from analysis_framework import NeedsData
from cicd_critical_path.algorithm import analyze_dag, scenarios, parse_workflow, InvalidWorkflow, MissingData
from cicd_critical_path.github import collect
from analysis_services.explanations import domain_errors, template
from .common import FactsAnalyzer, obj, array, TEXT, EVIDENCE, reference_error
from .github_names import MatrixNameAdapter


class CriticalPathAnalyzer(FactsAnalyzer):
    identifier = '4.09'
    schema = obj({'summary': TEXT, 'evidence_ids': EVIDENCE,
                  'bottlenecks': array(obj({'job_id': TEXT, 'why': TEXT, 'evidence_ids': EVIDENCE})),
                  'recommendations': array(obj({'action_id': TEXT, 'rationale': TEXT,
                                               'risk': {'enum': ['low', 'medium', 'high']}, 'evidence_ids': EVIDENCE})),
                  'caveats': array(TEXT)})
    instructions = ('Explique le chemin critique fourni, jamais un chemin recalculé. '
                    'Recommande seulement candidate_actions. Les gains et dépendances sont des hypothèses, '
                    'pas des modifications autorisées. Si low_confidence, chaque job concerné doit apparaître '
                    'avec son nom et faible confiance dans caveats. Utilise exclusivement les nombres pré-calculés.')

    def __init__(self, github_client=None):
        self.github_client = github_client
        self.validators = (self.domain,)

    def collect(self, inputs):
        try:
            if 'workflow_yaml' in inputs:
                jobs = parse_workflow(inputs['workflow_yaml'])
                stats = inputs.get('duration_statistics')
                if not stats:
                    raise NeedsData('measured_duration_statistics_required')
                for job in jobs:
                    if job not in stats or not all(k in stats[job] for k in ('duration_s', 'min_s', 'max_s', 'stddev_s', 'samples')):
                        raise NeedsData('complete_duration_statistics_required')
                return jobs, stats, inputs.get('metadata', {})
            if not all(inputs.get(k) for k in ('repo', 'workflow')):
                raise NeedsData('repo_and_workflow_required')
            adapter = MatrixNameAdapter(self.github_client)
            jobs, stats, metadata = collect(inputs['repo'], inputs['workflow'], inputs.get('runs', 10), client=adapter)
            metadata['display_name_normalization'] = 'unique original matrix-axis display names; duration observations unchanged'
            return jobs, stats, metadata
        except MissingData as exc:
            raise NeedsData(str(exc)) from exc
        except InvalidWorkflow:
            return {'invalid_workflow': True}

    def compute_facts(self, raw):
        if isinstance(raw, dict):
            return {'status': 'error', 'reason': 'invalid_workflow', 'evidence_ids': []}
        jobs, stats, metadata = raw
        durations = {j: stats[j]['duration_s'] for j in jobs}
        facts = analyze_dag(jobs, durations)
        # shares become explicitly dimensional percent fields for common validation.
        facts['shares_pct'] = facts.pop('shares')
        facts['statistics'] = stats
        facts['candidate_actions'] = scenarios(jobs, durations)
        facts['metadata'] = metadata
        facts['low_confidence_jobs'] = [j for j in jobs if stats[j]['samples'] < 3]
        facts['low_confidence'] = bool(facts['low_confidence_jobs'] or metadata.get('excluded_runs'))
        facts['evidence_ids'] = ['DAG-001'] + ['JOB-' + j for j in jobs]
        facts['evidence_ids'] += [a['action_id'] for a in facts['candidate_actions']]
        facts['limitations'] = ['Unlimited parallel resources; runner queues and matrix contention excluded.',
                                'Splitting jobs/removing dependencies are unverified hypotheses.']
        return facts

    @staticmethod
    def domain(value, facts):
        errors = domain_errors('4.09', value, facts)
        if facts['low_confidence'] and not any('confiance' in c.lower() or 'confidence' in c.lower() for c in value['caveats']):
            errors.append(reference_error('low_confidence_warning_missing'))
        return errors

    def template(self, facts):
        legacy = template('4.09', facts)
        return {'summary': legacy['summary'], 'bottlenecks': legacy['bottlenecks'],
                'recommendations': [], 'evidence_ids': ['DAG-001'],
                'caveats': ['Faible confiance : mesures comparables insuffisantes ou workflow modifié.']
                           + legacy['caveats'] if facts['low_confidence'] else legacy['caveats']}
