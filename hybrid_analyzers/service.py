"""Public consultative service. Never selects or downloads a model implicitly."""
from pathlib import Path
import os
from analysis_framework import Registry, FrameworkOllamaClient
from explainer_core.llm_client import FakeLLMClient
from explainer_core.pipeline import Audit
from analysis_framework.pipeline import analyze as run_pipeline
from .critical_path import CriticalPathAnalyzer
from .coverage import ChangeCoverageAnalyzer
from .failure_excerpt import FailureExcerptAnalyzer
from .flaky_test import FlakyTestAnalyzer


def make_registry(github_client=None):
    registry = Registry()
    for analyzer in (CriticalPathAnalyzer(github_client), ChangeCoverageAnalyzer(), FailureExcerptAnalyzer(), FlakyTestAnalyzer()):
        registry.register(analyzer)
    return registry


def analyze(analyzer_id, inputs, *, client=None, use_llm=True, out='artifacts/runs', github_client=None):
    try:
        if client is None and use_llm and os.environ.get('LLM_MODEL'):
            client = FrameworkOllamaClient(os.environ['LLM_MODEL'], timeout=float(os.environ.get('LLM_TIMEOUT_S', '120')))
        result = run_pipeline(analyzer_id, inputs, registry=make_registry(github_client),
                              client=client, use_llm=use_llm, out=out)
        # 1.01's deterministic extractor/rules is the required fallback source.
        if analyzer_id == '1.01' and result['validation']['source'] == 'template_fallback':
            result['validation']['source'] = 'rules'
        result['authorizes_execution'] = False
        Audit(out, client or FakeLLMClient([], model='rules-no-model')).write({'event': 'service_result', 'result': result})
        return result
    except Exception as exc:
        return {'analyzer': analyzer_id, 'status': 'error', 'status_label': 'prototype',
                'facts': {}, 'analysis': {'message': 'analysis_configuration_failed', 'error_type': type(exc).__name__},
                'validation': {'source': 'rules', 'schema_ok': False, 'references_ok': False,
                               'numbers_ok': False, 'attempts': 0}, 'evidence_ids': [], 'authorizes_execution': False}


def analyze_critical_path(repo, workflow, runs=10, **kwargs):
    return analyze('4.09', {'repo': repo, 'workflow': workflow, 'runs': runs}, **kwargs)


def analyze_change_coverage(base, head, coverage_path, *, repo='.', **kwargs):
    return analyze('3.06', {'repo': str(Path(repo)), 'base': base, 'head': head,
                          'coverage_path': str(coverage_path)}, **kwargs)


def analyze_failure_excerpt(log, **kwargs):
    return analyze('1.01', {'log': log}, **kwargs)


def analyze_flaky_test(inputs, **kwargs):
    return analyze('1.04', inputs, **kwargs)
