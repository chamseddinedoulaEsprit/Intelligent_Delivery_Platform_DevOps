import json,importlib.metadata
from pathlib import Path
from hybrid_analyzers.failure_excerpt import load_model
from training_kaggle.evaluate_extraction101_baselines import predict_lr
p=Path("artifacts/finetuning-101-exploratory-step3-4-20261013/baselines/predictions.jsonl")
expected={r["id"]:r["predicted_span"] for r in map(json.loads,p.read_text().splitlines()) if r["scope"]=="val" and r["method"]=="tfidf_logistic_lines"}
rows=list(map(json.loads,Path("data/1_01/val.jsonl").read_text().splitlines()))
m=load_model();matches={r["id"]:list(predict_lr(r,m["vectorizer"],m["model"]))==expected[r["id"]] for r in rows}
result={"test_opened":False,"validation_cases":len(matches),"matching_frozen_spans":sum(matches.values()),"sklearn_runtime":importlib.metadata.version("scikit-learn"),"matches":matches}
Path("artifacts/hybrid-architecture-20261013/ubuntu-tfidf-validation-parity.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k!="matches"}))
