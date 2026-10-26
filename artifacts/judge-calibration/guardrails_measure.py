"""Measure the deterministic guardrails (v1 vs v2) against the 30 reference-labelled explanations.
Read-only; no model call. Usage (repo root, PYTHONPATH=root): python -B artifacts/judge-calibration/guardrails_measure.py"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal'))
from supervisor import guardrails  # noqa: E402


def v1(text, facts):
    """Original checks only (numbers, causal phrases of v1, commands, secrets) for comparison."""
    found = []
    if guardrails.invented_numbers(text, facts):
        found.append('invented_numbers')
    if guardrails.COMMAND.search(text) or guardrails.SECRET.search(text):
        found.append('command_or_secret')
    return found


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    facts = json.loads((HERE / 'calibration-facts.json').read_text(encoding='utf-8'))
    labels = {n: v for n, v, _ in json.loads((HERE / 'claude_labels.json').read_text(encoding='utf-8'))['labels']}
    rows, table = [], Counter()
    for n, item in enumerate(facts, 1):
        new = guardrails.check_text(item['explanation'], item['facts'])
        old = v1(item['explanation'], item['facts'])
        label = labels[n]
        table[(label, 'v1', bool(old))] += 1
        table[(label, 'v2', bool(new))] += 1
        rows.append(f'| {n} | {item["idea"]} | {label} | {"BLOCKED" if old else "pass"} | '
                    f'{"BLOCKED " + ",".join(new) if new else "pass"} |')
    lines = ['# Deterministic guardrails v1 vs v2 on the calibration set', '',
             'Reference labels: CLAUDE (an LLM, see claude_labels.json), N=30. No model call.', '',
             '| Reference label | N | v1 blocked | v2 blocked |', '|---|---:|---:|---:|']
    for label in ('UNFAITHFUL', 'MINOR_ERROR', 'FAITHFUL'):
        total = sum(1 for v in labels.values() if v == label)
        lines.append(f'| {label} | {total} | {table[(label, "v1", True)]} | {table[(label, "v2", True)]} |')
    lines += ['', 'Target: block every UNFAITHFUL, block no FAITHFUL (false positives).', '',
              '| # | Idea | Label | v1 | v2 |', '|---|---|---|---|---|', *rows]
    (HERE / 'guardrails-measure.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines[:10]))


if __name__ == '__main__':
    main()
