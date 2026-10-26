"""Read-only workflow analysis; no workflow execution or modification."""
from .algorithm import analyze_dag, parse_workflow, scenarios


def analyze_critical_path(repo, workflow, runs=10, **kwargs):
    from .service import analyze_critical_path as analyze
    return analyze(repo, workflow, runs, **kwargs)
