from pathlib import Path
from analysis_services.explanations import failure, finish
from .algorithm import DEFAULT_EXCLUDES, calculate_coverage, read_changes
from .reports import read_coverage


def analyze_change_coverage(base, head, coverage_path, *, repo='.', excludes=DEFAULT_EXCLUDES,
                            llm_client=None, out='artifacts/runs', use_llm=True):
    try:
        if not Path(coverage_path).is_file():
            return failure('needs_data', 'Coverage report absent.')
        report = read_coverage(coverage_path)
        changes, sources, tests, provenance = read_changes(repo, base, head, excludes)
        facts = calculate_coverage(changes, report, sources=sources, test_paths=tests,
                                   **{k: provenance[k] for k in ('repo', 'base', 'head')})
        facts['ignored_files'] = provenance['ignored_files']
        return finish('3.06', facts, client=llm_client, out=out,
                      use_llm=use_llm and facts['status'] == 'coverage_gaps')
    except (FileNotFoundError, KeyError) as exc:
        return failure('needs_data', 'Required source or coverage data missing: ' + type(exc).__name__)
    except Exception:
        return failure('error', 'Change-coverage analysis failed; inspect revisions and report format.')
