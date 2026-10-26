"""Create an artifact-review notebook; no hidden reruns or test tuning."""
import json
from pathlib import Path

if __name__ == '__main__':
    folder = Path('pipeline_prototypes/notebooks'); folder.mkdir(exist_ok=True)
    path = folder / 'seven-prototypes-review.ipynb'
    markdown = '''# Seven prototypes — artifact review only

[FAIT] This notebook reads frozen reports. It does not train, install, call an LLM,
query OSV or open the sealed 1.01 test. Current 1.02 test is already evaluated;
do not tune any parameter on it. Prototype status for every idea.
'''
    code = '''from pathlib import Path
import json
root = Path.cwd()
if root.name == 'notebooks': root = root.parents[1]
p = root / 'artifacts/seven-prototypes-20261013/pipeline-failure-ml-attempt2/evaluation.json'
report = json.loads(p.read_text(encoding='utf-8'))
print(json.dumps({k: report[k] for k in ['selected_model','test','test_previous_observable_rate','paired_bootstrap']}, indent=2))
'''
    notebook = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
                'cells': [{'cell_type': 'markdown', 'id': 'scope', 'metadata': {}, 'source': markdown.splitlines(True)},
                          {'cell_type': 'code', 'id': 'frozen-reports', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': code.splitlines(True)}]}
    with path.open('x', encoding='utf-8') as handle: json.dump(notebook, handle, indent=2)
