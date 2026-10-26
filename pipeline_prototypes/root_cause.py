"""Evidence dossier adapter, reusing the common explanation/validation pipeline."""
from analysis_framework import NeedsData, Registry
from analysis_framework.pipeline import analyze
from hybrid_analyzers.common import FactsAnalyzer, obj, array, TEXT, EVIDENCE, reference_error
from delivery_agents.operations import compute


class RootCauseAnalyzer(FactsAnalyzer):
    identifier = '2.02'
    schema = obj({'root_cause_service': {'type': ['string', 'null']}, 'root_cause_type': {'type': ['string', 'null']},
                  'confidence': {'type': 'null'}, 'explanation': TEXT, 'evidence_ids': EVIDENCE,
                  'hypothesis_only': {'const': True}, 'caveats': array(TEXT)})
    instructions = ('Produis une hypothèse à partir des seules observations, pas une cause confirmée. '
                    'root_cause_service doit être un service fourni, root_cause_type un type proposé et étayé ; '
                    'sans indice ils restent null. confidence reste null. Cite les preuves et avertis non confirmé.')

    def __init__(self): self.validators = (self.domain,)

    def collect(self, inputs):
        if not inputs.get('decision_at') or not inputs.get('observations'):
            raise NeedsData('timestamped_observations_required')
        return inputs

    def compute_facts(self, raw):
        dossier = compute('2.02', raw)
        observations = dossier['data']['facts']
        evidence = [row['id'] for row in observations if row.get('id')]
        return {'observations': observations, 'candidate_services': sorted({r['service'] for r in observations if r.get('service')}),
                'candidate_types': sorted({r['hypothesis_type'] for r in observations if r.get('hypothesis_type')}),
                'confirmed_cause': None, 'evidence_ids': evidence,
                'status': 'ok' if evidence else 'needs_data',
                'limitations': dossier['limitations']}

    @staticmethod
    def domain(value, facts):
        errors = []
        if value['root_cause_service'] is not None and value['root_cause_service'] not in facts['candidate_services']:
            errors.append(reference_error('service_not_in_observations'))
        if value['root_cause_type'] is not None and value['root_cause_type'] not in facts['candidate_types']:
            errors.append(reference_error('type_not_in_observations'))
        if not any('non confirm' in c.lower() for c in value['caveats']):
            errors.append(reference_error('causality_warning_missing'))
        service = value['root_cause_service']
        if service and not any(row.get('service') == service and row['id'] in value['evidence_ids'] for row in facts['observations']):
            errors.append(reference_error('service_not_linked_to_cited_observation'))
        return errors

    def template(self, facts):
        return {'root_cause_service': None, 'root_cause_type': None, 'confidence': None,
                'explanation': 'Observations sourcées disponibles ; aucune cause confirmée.',
                'evidence_ids': facts['evidence_ids'], 'hypothesis_only': True,
                'caveats': ['Hypothèses non confirmées, une intervention contrôlée reste nécessaire.']}


def explain(inputs, client=None, out='artifacts/runs'):
    registry = Registry(); registry.register(RootCauseAnalyzer())
    output = analyze('2.02', inputs, registry=registry, client=client, out=out)
    output['authorizes_execution'] = False
    return output
