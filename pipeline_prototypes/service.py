"""Seven functions, stable needs_data/error behavior, advisory only."""
from .common import result, audit_result

ENDPOINTS = {'predict-pipeline-failure': '1.02', 'evaluate-action': '2.01',
             'root-cause-analysis': '2.02', 'rank-remediations': '2.08',
             'scan-dependencies': '3.03', 'detect-config-drift': '3.04', 'propagate-risk': '4.02'}


def analyze(idea, inputs, *, client=None, osv_client=None, out='artifacts/runs', model_dir=None):
    try:
        if not isinstance(inputs, dict):
            return result(idea, status='needs_data', missing=['JSON_object_input'])
        if idea == '1.02':
            from .predictor import predict
            output = predict(inputs, model_dir)
        elif idea == '2.02':
            from .root_cause import explain
            output = explain(inputs, client, out)
        elif idea in ('2.01', '2.08', '4.02'):
            from .operations import action_risk, remediation_rank, propagation
            output = {'2.01': action_risk, '2.08': remediation_rank, '4.02': propagation}[idea](inputs)
        elif idea == '3.03':
            from .dependencies import scan
            output = scan(inputs, osv_client)
        elif idea == '3.04':
            from .drift import detect
            output = detect(inputs)
        else:
            output = result(idea, status='error', missing=['unknown_analyzer'])
        return audit_result(inputs, output, out)
    except Exception as exc:
        return result(idea, status='error', analysis={'message': 'analysis_failed', 'error_type': type(exc).__name__})


def predict_pipeline_failure(inputs, **kwargs): return analyze('1.02', inputs, **kwargs)
def evaluate_action(inputs, **kwargs): return analyze('2.01', inputs, **kwargs)
def root_cause_analysis(inputs, **kwargs): return analyze('2.02', inputs, **kwargs)
def rank_remediations(inputs, **kwargs): return analyze('2.08', inputs, **kwargs)
def scan_dependencies(inputs, **kwargs): return analyze('3.03', inputs, **kwargs)
def detect_config_drift(inputs, **kwargs): return analyze('3.04', inputs, **kwargs)
def propagate_risk(inputs, **kwargs): return analyze('4.02', inputs, **kwargs)
