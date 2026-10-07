"""One real inference on preserved 1.02 input/calculation, without refitting."""
import json
from pathlib import Path
from .review_v21 import propose
from .runtime import save
root=Path(__file__).resolve().parents[1]
campaign=root/'lab/results/review-v2-20261005/final01'
cases=json.loads((campaign/'cases.json').read_text())
case=next(c for c in cases if c['id']=='1.02-nominal')
previous=json.loads((campaign/'paired/1.02-nominal-v2.json').read_text())
result=propose('1.02',case['input'],previous['specialist'],{'kind':'fictional_evaluation_case'})
out=root/'lab/results/score-fix-20261007/live-1.02-interpretation.json'
if out.exists():raise FileExistsError(out)
save(out,result)
print(json.dumps({'status':result['status'],'decision':result.get('proposal',{}).get('decision'),
 'score':result['specialist']['computed']['data'].get('class_score'),'proposal':result.get('proposal'),
 'issues':result.get('verification',{}).get('issues')},ensure_ascii=False))
