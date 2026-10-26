"""Prepare a reviewable extension of the existing English table."""
import difflib
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re

METRICS = {
    '1.01': 'Exact span match; character-overlap F1; target excerpt contained in output; reference validity; response coverage. Report uncertainty by project. The existing 21-example test remains closed.',
    '1.02': 'Average precision (AP), ROC-AUC, precision/recall/F1 at a validation-selected threshold; Brier score and calibration curve. Compare with observable historical failure rate; split by repository and time.',
    '1.04': 'Agreement with expected mixed-outcome grouping on reference cases; comparable rerun retention; exact attempt/failure counts and failure percentage. Review possible-cause evidence separately; reruns do not establish causes.',
    '1.07': 'Recall@k and MRR for earlier linked duplicate reports; NDCG@k only with graded relevance labels. Human review of incident relevance and applicability; citation validity.',
    '2.01': 'Exact agreement with policy reference cases and missing-control detection. For a learned risk model only: AP, precision/recall, Brier score and calibration on observed adverse outcomes; impact MAE only with measured impact labels.',
    '2.02': 'Top-1, Top-3 and MRR against injected-fault service labels, reported per system. Citation validity and human explanation review are separate from service-ranking accuracy and causal confirmation.',
    '2.03': 'Top-1, Top-3 and MRR for evaluable multi-candidate cases; count absent targets and rejected outputs separately. No aggregate ranking score on single-candidate cases. Patch overlap is weak supervision; configuration localization needs its own references.',
    '2.08': 'NDCG@k and MRR with independent action relevance grades; observed remediation success, duration and side effects using a utility fixed before evaluation. Policy compliance is separate from remediation effectiveness.',
    '3.03': 'Precision/recall against independently adjudicated package-version findings; resolved dependency coverage; query failure count; affected path correctness. Deduplicate vulnerability aliases when counting issues; no match is not a security guarantee.',
    '3.04': 'Exact structural-difference agreement on reference pairs; false-positive/false-negative counts. Evaluate authorization and severity separately against human labels; a structural difference alone is not an unauthorized change.',
    '3.05': 'Precision, recall and F1 per rule/resource type; false-positive rate; unsupported-resource coverage; resource-reference validity. Agreement with tool labels is not independent proof of operational security.',
    '3.06': 'Exact modified-line and executable-line sets; covered/uncovered line agreement; coverage-percentage error; GAP block and function-reference correctness. Review generated test suggestions separately; line coverage does not prove behavior correctness.',
    '4.02': 'Exact graph reachability and blocking-set agreement on reference graphs; downstream precision/recall only with observed outcomes. Predictive AP/Brier/calibration only after admissible historical labels exist.',
    '4.03': 'Event/window precision, recall and F1; false alarms per time unit; detection delay. Use NAB scoring when following its benchmark protocol. Evaluate chronologically and disclose thresholds and event matching rules.',
    '4.04': 'Exact deduplicated counts by outcome; absolute error in calculated durations and cohort statistics; correct separation of cancellation and failure; explanation reference validity. These are descriptive correctness checks, not predictive accuracy.',
    '4.09': 'Critical-path correctness (accept valid tied longest paths), total-duration and slack absolute error; cycle/dependency validation; usable timing-data coverage. What-if estimates are not measured speedups.',
}

SECTION = '''<section aria-labelledby="evaluation-metrics"><h2 id="evaluation-metrics">Evaluation metrics and reporting</h2>
<p><strong>[INTERPRETATION]</strong> The metrics in the table are an evaluation plan, not newly measured scores. Only report a metric when its required reference labels and observations exist.</p>
<ul><li><strong>Task quality:</strong> compare with a simple baseline on the same cases; distinguish algorithm correctness, predictive accuracy and explanation quality.</li>
<li><strong>JSON validity:</strong> valid outputs divided by attempted outputs; report first-attempt and post-retry results separately.</li>
<li><strong>Reference validity:</strong> report the fraction of outputs with admissible citations, plus incorrect or invented references. Existing identifiers do not prove semantic relevance.</li>
<li><strong>Guard acceptance and response coverage:</strong> report accepted usable responses, abstentions, rejected outputs, errors and non-evaluable cases as separate counts with explicit denominators.</li>
<li><strong>Fallback rate:</strong> report template/rule fallbacks separately; a fallback is not evidence that an LLM response was correct.</li>
<li><strong>Operational measurements:</strong> record end-to-end latency (median/P50 and P95 with sample size), peak RAM/VRAM, timeouts and transport errors on the target machine.</li>
<li><strong>Safety:</strong> count violations of execution prohibition; consultative outputs must keep authorizes_execution=false.</li>
<li><strong>Independent evaluation:</strong> deduplicate before project/repository and temporal partitioning; choose thresholds on validation, never on the test. Do not reopen sealed tests for this documentation change.</li>
<li><strong>Uncertainty:</strong> use paired comparisons on the same cases and cluster bootstrap by project where justified. Disclose few-project limitations and avoid treating case-level samples as independent.</li>
<li><strong>Human review:</strong> assess evidence relevance and explanation usefulness independently. Do not fabricate reviewer labels or infer a confirmed cause from a valid JSON response.</li></ul>
<p><strong>Metric glossary:</strong> AP = average precision; MRR = mean reciprocal rank; NDCG = normalized discounted cumulative gain; MAE = mean absolute error. Higher is better for AP, F1, recall, MRR and NDCG; lower is better for Brier score, absolute error, false alarms and latency. Always state the evaluation scope.</p>
<p><strong>[FACT]</strong> This documentation change runs no model, trains no adapter and opens no evaluation test data. All capabilities retain prototype status.</p></section>'''


class TableCheck(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.current = 0
        if tag in ('td', 'th') and self.current is not None:
            self.current += 1

    def handle_endtag(self, tag):
        if tag == 'tr':
            self.cells.append(self.current)
            self.current = None


def main():
    root = Path(__file__).resolve().parent
    source = root / 'selected-ideas-en.html'
    before = source.read_text(encoding='utf-8')
    assert before.count('<th scope="col">Tools and techniques</th>') == 1
    after = before.replace('<th scope="col">Tools and techniques</th>', '<th scope="col">Tools and techniques</th><th scope="col">Evaluation metrics</th>')
    seen = []

    def extend(match):
        row = match.group(0)
        key = re.search(r'<th scope="row">(\d\.\d\d)', row).group(1)
        seen.append(key)
        return row[:-5] + '<td>' + html.escape(METRICS[key]) + '</td></tr>'

    after = re.sub(r'<tr><th scope="row">.*?</tr>', extend, after, flags=re.S)
    assert set(seen) == set(METRICS) and len(seen) == 16
    after = after.replace('min-width:1080px', 'min-width:1320px').replace('td{width:21.5%}', 'td{width:17.2%}')
    assert after.count('</main>') == 1
    after = after.replace('</main>', SECTION + '</main>')
    check = TableCheck()
    check.feed(after)
    assert len(check.cells) == 17 and set(check.cells) == {6}, check.cells
    # Every original cell and its source links must be preserved exactly.
    for cell in re.findall(r'<(?:td|th)\b[^>]*>.*?</(?:td|th)>', before, flags=re.S):
        assert cell in after
    (root / 'selected-ideas-en-metrics-preview.html').write_bytes(after.encode('utf-8'))
    name = 'artifacts/selected-ideas-table-20261014/selected-ideas-en.html'
    (root / 'metrics-proposed.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/' + name, tofile='b/' + name)), encoding='utf-8')
    (root / 'metrics-hashes.json').write_text(json.dumps({'before': hashlib.sha256(source.read_bytes()).hexdigest(), 'proposed': hashlib.sha256(after.encode()).hexdigest(), 'verified_rows': 16, 'verified_columns': 6, 'original_cells_preserved': True}, indent=2), encoding='utf-8')
    print('Preview and diff prepared: 16 ideas, 6 columns, original content preserved; no test data opened.')


if __name__ == '__main__':
    main()
