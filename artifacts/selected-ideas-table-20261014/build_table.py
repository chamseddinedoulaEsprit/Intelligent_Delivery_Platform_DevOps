"""Render the requested English portfolio table as HTML and CSV, without dependencies."""
import csv
import html
import json
from pathlib import Path

ROWS = [
    ('1.01 — Decisive CI log excerpt', 'Suggest the log passage explaining a build failure, with exact line references.', 'Rank lines or passages; verify that quoted text exists in the original log.', 'LogChunks: manually annotated excerpts, CC BY 4.0. Retained split: 112 train / 20 validation / 21 test; exploratory.', 'TF-IDF, logistic regression, regex baseline, scikit-learn. Evaluate character F1, exact spans and citation validity.', 'https://zenodo.org/records/3632351'),
    ('1.02 — Pipeline failure prediction', 'Estimate failure risk using information available before pipeline execution.', 'Extract commit characteristics and completed historical runs; evaluate without future-data leakage.', 'GADFPD v1, CC BY 4.0, plus actual pipeline history. The observed model remains below the historical baseline in average precision.', 'Logistic regression, Random Forest, XGBoost or LightGBM; score calibration and chronological, repository-separated evaluation.', 'https://data.mendeley.com/datasets/mggwn7rj9f/1'),
    ('1.04 — Observed test instability', 'Identify contradictory pass/fail outcomes across comparable reruns.', 'Group attempts by test, commit and execution conditions. Possible causes remain unconfirmed.', 'Actual rerun results, logs, seeds, order and environment identifiers. No admissible training corpus retained for cause categorization.', 'pytest/JUnit reports, deterministic rules, optional LLM explanation. Current minimum: three comparable attempts.', ''),
    ('1.07 — Similar incident retrieval', 'Retrieve earlier reports resembling a current incident and explain differences.', 'Search and rank earlier reports; return references. Similarity does not establish that an earlier fix applies.', 'GitBugs declares CC BY 4.0; bug reports and duplicate links. Bug similarity does not prove operational remediation suitability.', 'BM25, TF-IDF, embeddings and vector indexes; optional LLM explanation. Evaluate Recall@k and MRR chronologically.', 'https://github.com/av9ash/gitbugs'),
    ('2.01 — Action risk assessment', 'Assess proposed actions using destructiveness, reversibility and operational controls.', 'Compute policy checks. Failure probabilities require actual action outcomes and independent model evaluation.', 'No admissible action-outcome dataset verified for this task. AIOpsLab is an experimentation framework, not a ready-made table of calibrated risks.', 'Policy engine now; calibrated classical models only after outcome collection. Policy levels are not failure probabilities.', 'https://github.com/microsoft/AIOpsLab'),
    ('2.02 — Root-cause hypotheses', 'Rank possible faulty services or mechanisms from incident evidence.', 'Combine metrics, logs, traces and dependencies; attach supporting observations to hypotheses.', 'RCAEval provides telemetry and injected-fault labels; these are not human-written causal explanations.', 'Prometheus/OpenTelemetry, median/MAD, correlations and ranking; optional LLM explanation. Evaluate Top-1, Top-3 and MRR across independent systems.', 'https://github.com/phamquiluan/RCAEval'),
    ('2.03 — Failure localization', 'Suggest a component, configuration path or source file to investigate.', 'Match log signatures to components. For code localization, build candidate files from observed traces and code context.', 'Runtime logs and configuration for the current profile. Defects4J supports code-localization experiments; patch overlap is a weak target, not causal proof.', 'Signature matching, BM25, stack traces, code analysis and guarded LLM ranking. Evaluate configuration and source-file localization separately.', 'https://github.com/rjust/defects4j'),
    ('2.08 — Remediation ranking', 'Prioritize remediation options while respecting operational policy.', 'Filter incompatible actions; rank admissible options using observed outcomes when available.', 'No admissible corpus of comparable executed remediation alternatives verified locally. Root-cause labels cannot replace action outcomes.', 'Policy rules now; LambdaMART or XGBoost ranking after data collection. Evaluate NDCG@k and observed utility fixed before evaluation.', ''),
    ('3.03 — Dependency vulnerability analysis', 'Identify known vulnerabilities and affected dependency paths.', 'Resolve package versions and dependency graphs; query vulnerability records and disclose scan coverage.', 'OSV, project lockfiles and SBOMs. A vulnerability lookup database is not automatically a training corpus.', 'OSV API/Scanner, lockfile parsers, CycloneDX/SPDX and graph traversal. An LLM may explain findings but cannot certify upgrade safety.', 'https://osv.dev/'),
    ('3.04 — Configuration drift detection', 'Detect changes between expected and current configurations.', 'Compare structured trees; distinguish differences, authorized changes and explicit policy violations.', 'cfgdrift corpus-v1 audited locally. Annotation and underlying-content licenses differ. Retained annotations are insufficient for 200 training examples.', 'JSON/YAML parsers, structural comparison, JSON Pointers and policy rules. Semantic interpretation needs separately measurable labels.', 'https://github.com/Dongzhiyu0402/cfgdrift/tree/3a9345ec2f0d251b6eaaacbdd2976cd512452b06/benchmark/corpus-v1'),
    ('3.05 — IaC misconfiguration detection', 'Detect risky infrastructure settings and explain affected resources.', 'Parse infrastructure definitions, apply security checks and cite resources and rules.', 'Checkov public checks and fixtures. Tool fixtures do not automatically represent real infrastructure diversity.', 'Checkov, HCL/YAML parsing, bounded security rules and guarded Qwen explanations. Measure detections, false positives, references and scope.', 'https://github.com/bridgecrewio/checkov'),
    ('3.06 — Changed-code coverage', 'Find executable changed lines not exercised by tests and suggest additional tests.', 'Intersect Git changes with actual coverage reports; produce referenced GAP blocks.', 'Git repository and coverage.py, JaCoCo, Cobertura or LCOV reports. Defects4J cases require real test execution to obtain coverage.', 'git diff -U0, coverage adapters and Python AST. Deterministic calculation; optional LLM suggestions. No fine-tuning needed for the coverage calculation.', 'https://github.com/rjust/defects4j'),
    ('4.02 — Cross-pipeline propagation', 'Identify pipelines potentially blocked or affected by an upstream failure.', 'Traverse typed dependency graphs; distinguish possible reachability from observed downstream failure.', 'Pipeline graphs and timestamped states. No admissible historical graph corpus with downstream outcome labels verified for this predictor.', 'Graph traversal now; classical prediction baselines before GraphSAGE. Downstream probabilities require independent calibration.', ''),
    ('4.03 — Anomaly detection', 'Detect unusual measurements relative to a comparable historical baseline.', 'Score deviations chronologically; an anomaly does not establish a confirmed incident.', 'Numenta Anomaly Benchmark (NAB): time series and annotations. Review licenses and provenance of selected sub-sources.', 'Median/MAD, EWMA or Isolation Forest; optional LLM explanation. Evaluate false positives, recall and detection delay.', 'https://github.com/numenta/NAB'),
    ('4.04 — CI/CD behavior analysis', 'Describe outcomes, durations and patterns across comparable pipeline cohorts.', 'Deduplicate runs; distinguish success, failure and cancellation; calculate descriptive statistics.', 'Actual GitHub Actions/Jenkins history. Public run metadata are not human-annotated explanations.', 'pandas/SQL and deterministic aggregations; LLM explanation. The Qwen base branch does not establish an advantage for the fine-tuned adapter.', ''),
    ('4.09 — Critical-path analysis', 'Identify the job chain constraining workflow duration and examine hypothetical improvements.', 'Parse needs; collect job timings; calculate weighted DAG longest path, slack and what-if scenarios.', 'Workflow YAML and job durations from the GitHub Actions API. No training dataset required for the calculation.', 'PyYAML, API/cache, topological sorting and weighted longest path. Proposed speedups remain hypothetical until measured.', 'https://docs.github.com/en/rest/actions/workflow-jobs'),
]


def main():
    root = Path(__file__).resolve().parent
    headers = ['ID — Idea', 'Description', 'Implementation approach', 'Dataset or required data', 'Tools and techniques']
    body = []
    for row in ROWS:
        cells = []
        for index, value in enumerate(row[:5]):
            content = html.escape(value)
            if index == 3 and row[5]:
                content += '<br><a href="' + html.escape(row[5], quote=True) + '">Official source</a>'
            cells.append(('<th scope="row">' if index == 0 else '<td>') + content + ('</th>' if index == 0 else '</td>'))
        body.append('<tr>' + ''.join(cells) + '</tr>')
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Intelligent Delivery Platform — 16 selected ideas</title>
<style>body{font:16px/1.5 system-ui,sans-serif;color:#182233;margin:0;background:#f5f7fa}main{max-width:1700px;margin:auto;padding:28px}h1{font-size:28px}p{max-width:1050px}.table-wrap{overflow:auto;background:white;border:1px solid #ccd4df;border-radius:8px}table{border-collapse:collapse;width:100%;min-width:1080px}caption{text-align:left;padding:16px;font-weight:bold}th,td{padding:14px;text-align:left;vertical-align:top;border:1px solid #d9dfe8}thead th{background:#233c66;color:white}tbody th{width:14%;background:#edf2f9}tbody tr:nth-child(even) td{background:#f8fafc}td{width:21.5%}a{color:#174d99}@media print{@page{size:A3 landscape;margin:12mm}body{background:white;font-size:11px}main{padding:0;max-width:none}.table-wrap{overflow:visible;border:0}table{min-width:0}thead{display:table-header-group}tr{break-inside:avoid}th,td{padding:8px}a{color:inherit}}</style>
<main><h1>Intelligent Delivery Platform — 16 selected ideas</h1>
<p><strong>[FACT]</strong> These 16 ideas are included in the application as consultative prototypes. Integration does not establish production accuracy or confirm a cause.</p>
<p><strong>[INTERPRETATION]</strong> Implementation approaches and techniques below describe how to build or improve each capability. Proposed tools are not necessarily installed.</p>
<p><strong>[UNKNOWN]</strong> Unverified or missing training data are explicitly identified. No missing data or model performance is invented.</p>
<div class="table-wrap"><table><caption>English portfolio table — 14 October 2026</caption><thead><tr>'''
    page += ''.join('<th scope="col">' + html.escape(h) + '</th>' for h in headers)
    page += '</tr></thead><tbody>' + ''.join(body) + '</tbody></table></div><p><strong>[FACT]</strong> The 48 demonstration scenarios check functionality and safeguards. They are not an independent accuracy benchmark.</p></main></html>'
    (root / 'selected-ideas-en.html').write_text(page, encoding='utf-8')
    with (root / 'selected-ideas-en.csv').open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(headers + ['Source URL'])
        writer.writerows(ROWS)
    (root / 'selected-ideas-en.json').write_text(json.dumps([dict(zip(headers + ['Source URL'], r)) for r in ROWS], ensure_ascii=False, indent=2), encoding='utf-8')
    assert len(ROWS) == 16
    assert page.count('<th scope="row">') == 16
    print('English HTML table and UTF-8 CSV created; 16 rows and 5 display columns verified.')


if __name__ == '__main__':
    main()
