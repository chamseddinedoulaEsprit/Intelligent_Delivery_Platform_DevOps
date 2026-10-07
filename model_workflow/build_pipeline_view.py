"""Embed source-grounded pipeline documentation in the standalone local UI.

No imports of model runtimes, no inference, and no changes to archived evidence.
Run after changing contracts: python -m model_workflow.build_pipeline_view
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def literal(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding='utf-8'))
    for item in tree.body:
        if isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in item.targets):
            return ast.literal_eval(item.value)
    raise ValueError(name)


def build():
    specs = literal('delivery_agents/catalog.py', 'ROWS')
    decisions = literal('platform_lab/contracts.py', 'DECISIONS')
    fields = literal('platform_lab/contracts.py', 'DATA_FIELDS')
    rules = literal('model_workflow/review_v21.py', 'RULES')
    revisions = literal('model_workflow/idea_revisions.py', 'REVISIONS')
    features = literal('delivery_agents/operations.py', 'FEATURES')
    data = {}
    for aid, name, selection, method, required, objective in specs:
        numeric = aid in features
        data[aid] = dict(method=method, required=['decision_at', *required],
            decisions=['needs_data', *decisions[aid].split()], rule=rules[aid],
            outputs=fields.get(aid, 'class_score:fraction score_type:string model_version:string model_scope:string training_as_of:string production_approved:boolean'),
            numeric=numeric, features=features.get(aid, []),
            controlled=numeric or aid == '2.01' or revisions.get(aid) in ('retrieval','numeric','ranking','iac','readiness','graph','anomaly','analytics','forecast','critical_path','dossier'))
    assert len(data) == 31
    target = ROOT / 'model_workflow/dashboard.html'
    html = target.read_text(encoding='utf-8')
    start, end = '// BEGIN PIPELINE VIEW', '// END PIPELINE VIEW'
    if start in html:
        left, rest = html.split(start, 1)
        html = left + rest.split(end, 1)[1]
    js = (ROOT / 'model_workflow/pipeline_view.js').read_text(encoding='utf-8')
    block = start + '\nconst pipelineCatalog=' + json.dumps(data, ensure_ascii=False) + ';\n' + js + '\n' + end
    html = html.replace('</script>', block + '\n</script>')
    css_start, css_end = '/* BEGIN PIPELINE STYLE */', '/* END PIPELINE STYLE */'
    if css_start in html:
        left, rest = html.split(css_start, 1)
        html = left + rest.split(css_end, 1)[1]
    css = (ROOT / 'model_workflow/pipeline_view.css').read_text(encoding='utf-8')
    html = html.replace('</style>', css_start + '\n' + css + '\n' + css_end + '</style>')
    target.write_text(html, encoding='utf-8')
    print(json.dumps({'ideas': len(data), 'output': str(target), 'inference': False}))


if __name__ == '__main__':
    build()
