"""Coverage adapters and diff engine are reused without changes."""
import ast
import re
from pathlib import Path
from analysis_framework import NeedsData
from change_coverage.algorithm import read_changes, calculate_coverage, DEFAULT_EXCLUDES, git
from change_coverage.reports import read_coverage
from analysis_services.explanations import domain_errors, template, schema_for
from .common import FactsAnalyzer, reference_error


class ChangeCoverageAnalyzer(FactsAnalyzer):
    identifier = '3.06'
    # Reuse schema with additive optional fields, leave existing file intact.
    schema = schema_for('3.06')
    schema['properties']['test_suggestions']['items']['properties'].update({
        'test_code': {'type': 'string', 'maxLength': 4000},
        'function': {'type': 'string'}, 'lines': {'type': 'array', 'items': {'type': 'integer', 'minimum': 1}}})
    instructions = ('Explique les gaps calculés. Ne confonds pas couverture et qualité des assertions. '
                    'Les comportements non testés sont des risques possibles. Cite gap_id et evidence_ids. '
                    'target_file doit être celui du gap. Une fonction doit apparaître dans code_excerpt. '
                    'Du code de test Python facultatif doit être syntaxiquement valide ; il ne sera jamais exécuté.')

    def __init__(self):
        self.validators = (self.domain,)

    def collect(self, inputs):
        for name in ('repo', 'base', 'head', 'coverage_path'):
            if not inputs.get(name):
                raise NeedsData('repo_base_head_coverage_required')
        root = Path(inputs['repo']).resolve()
        coverage = Path(inputs['coverage_path'])
        if not coverage.is_absolute():
            coverage = root / coverage
        if not coverage.is_file():
            raise NeedsData('coverage_report_missing')
        changes, sources, tests, metadata = read_changes(root, inputs['base'], inputs['head'],
                                                       excludes=tuple(inputs.get('excludes', DEFAULT_EXCLUDES)))
        report = read_coverage(coverage)
        test_sources = {}
        for path in tests[:200]:
            test_sources[path] = git(root, 'show', metadata['head'] + ':' + path).decode('utf-8', errors='replace')
        return changes, sources, tests, metadata, report, test_sources

    def compute_facts(self, raw):
        changes, sources, tests, metadata, report, test_sources = raw
        facts = calculate_coverage(changes, report, sources=sources, test_paths=tests,
                                   head=metadata['head'], base=metadata['base'], repo=metadata['repo'])
        facts['non_executable_changed_lines'] = {}
        for file, lines in changes.items():
            covered = report.get_covered_lines(file)
            missing = report.get_uncovered_lines(file)
            if covered is not None:
                facts['non_executable_changed_lines'][file] = sorted(set(lines) - (covered | missing))
        # Imports are actual source evidence; the legacy filename heuristic is replaced in facts only.
        for gap in facts['gaps']:
            module = Path(gap['file']).with_suffix('').as_posix().replace('/', '.')
            gap['existing_tests'] = [name for name, source in test_sources.items()
                                     if re.search(r'\b(?:from\s+' + re.escape(module) + r'\s+import|import\s+' + re.escape(module) + r'\b)', source)]
            gap['test_reference_method'] = 'explicit textual import; no proof of execution/assertion quality'
        if facts['status'] not in ('covered', 'coverage_gaps', 'needs_data'):
            facts['status'] = 'needs_data'
        if facts['changed_executable_lines'] == 0:
            facts['status'] = 'needs_data'
            facts['missing'].append('no_changed_executable_lines')
        return facts

    def use_llm(self, facts):
        return facts['status'] == 'coverage_gaps'

    @staticmethod
    def domain(value, facts):
        errors = domain_errors('3.06', value, facts)
        gaps = {g['gap_id']: g for g in facts['gaps']}
        for row in value['test_suggestions']:
            gap = gaps.get(row['gap_id'])
            if gap is None:
                continue
            if row.get('function') and not re.search(r'\b' + re.escape(row['function']) + r'\b', gap['code_excerpt']):
                errors.append(reference_error('function_absent_from_excerpt'))
            if any(line not in gap['lines'] for line in row.get('lines', [])):
                errors.append(reference_error('line_not_in_gap'))
            if 'test_code' in row:
                if not gap['file'].endswith('.py'):
                    errors.append(reference_error('python_test_code_for_non_python_gap'))
                else:
                    try:
                        ast.parse(row['test_code'])
                    except SyntaxError:
                        errors.append(reference_error('invalid_python_test_syntax'))
        return errors

    def template(self, facts):
        return template('3.06', facts)
