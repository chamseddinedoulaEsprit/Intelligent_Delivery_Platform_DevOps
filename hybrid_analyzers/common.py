from analysis_framework import Analyzer
from explainer_core.pipeline import canonical
from explainer_core.validation import walk

TEXT = {'type': 'string', 'maxLength': 1200}
EVIDENCE = {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1, 'uniqueItems': True}


def obj(properties, required=None):
    return {'type': 'object', 'properties': properties, 'required': list(properties) if required is None else required,
            'additionalProperties': False}


def array(item, maximum=100):
    return {'type': 'array', 'items': item, 'maxItems': maximum}


def reference_error(reason):
    return {'type': 'reference', 'reason': reason}


class FactsAnalyzer(Analyzer):
    def build_prompt(self, facts):
        return self.instructions, canonical({'facts': facts})


def strings(value):
    return '\n'.join(node for _, node in walk(value) if isinstance(node, str))
