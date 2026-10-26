from .algorithm import calculate_coverage


def analyze_change_coverage(base, head, coverage_path, **kwargs):
    from .service import analyze_change_coverage as analyze
    return analyze(base, head, coverage_path, **kwargs)
