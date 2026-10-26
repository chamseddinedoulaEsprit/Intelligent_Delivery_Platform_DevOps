"""Collect verified Kaggle artifacts for the weak localization run."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(out_path):
    out = ROOT / out_path
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite collected artifacts: {out}")
    kaggle = ROOT / "training_kaggle/results/localization-weak-kaggle-v2"
    reports = ROOT / "training_kaggle/results/localization-weak-reports-v1"
    run_dir = kaggle / "localization-weak-patch-v3-qwen3-4b-qlora"
    eval_dir = kaggle / "localization-weak-patch-v3-evaluation"
    report_run = reports / "localization-weak-patch-v3-qwen3-4b-qlora"
    smoke_dir = reports / "localization-weak-smoke"
    required = [
        run_dir / "adapter/adapter_config.json",
        run_dir / "adapter/adapter_model.safetensors",
        report_run / "manifest.json",
        report_run / "training_metrics.json",
        report_run / "validation_loss.json",
        report_run / "training_log_history.json",
        smoke_dir / "training_metrics.json",
        smoke_dir / "training_log_history.json",
        reports / "weak-smoke-check.json",
        eval_dir / "weak_patch_metrics.json",
        eval_dir / "base-generations.jsonl",
        eval_dir / "weak_adapter-generations.jsonl",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("Kaggle run artifacts are incomplete: " + ", ".join(missing))
    manifest = json.loads((report_run / "manifest.json").read_text(encoding="utf-8"))
    smoke = json.loads((reports / "weak-smoke-check.json").read_text(encoding="utf-8"))
    metrics = json.loads((eval_dir / "weak_patch_metrics.json").read_text(encoding="utf-8"))
    if smoke.get("passed") is not True or not smoke.get("adapter_saved"):
        raise ValueError("Smoke test evidence does not show a successful adapter save")
    if manifest.get("supervision") != "weak_patch_file_overlap" or manifest.get("expert_validated") is not False:
        raise ValueError("Training manifest does not retain weak supervision metadata")
    if metrics.get("expert_validated") is not False or metrics.get("causal_validated") is not False:
        raise ValueError("Evaluation claims must remain unvalidated")

    out.mkdir(parents=True)
    shutil.copytree(run_dir / "adapter", out / "adapter")
    shutil.copytree(eval_dir, out / "evaluation")
    training_out = out / "training"
    training_out.mkdir()
    (training_out / "full").mkdir()
    for source in [report_run / "manifest.json", report_run / "training_metrics.json",
                   report_run / "validation_loss.json", report_run / "training_log_history.json"]:
        shutil.copyfile(source, training_out / "full" / source.name)
    (training_out / "smoke").mkdir()
    for source in [reports / "weak-smoke-check.json", smoke_dir / "training_metrics.json",
                   smoke_dir / "validation_loss.json", smoke_dir / "training_log_history.json"]:
        shutil.copyfile(source, training_out / "smoke" / source.name)
    shutil.copyfile(ROOT / "training_kaggle/datasets/localization-weak-patch-v3/manifest.json",
                    out / "corpus_manifest.json")

    audit = {}
    for experiment in ("base", "weak_adapter"):
        path = out / "evaluation" / f"{experiment}-generations.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        audit[experiment] = {
            "cases": len(rows),
            "schema_valid": sum(row.get("schema_valid") is True for row in rows),
            "invalid_by_error": {},
            "invalid_cases": [],
        }
        for row in rows:
            if row.get("schema_valid"):
                continue
            for error in row.get("errors", []):
                audit[experiment]["invalid_by_error"][error] = audit[experiment]["invalid_by_error"].get(error, 0) + 1
            audit[experiment]["invalid_cases"].append({"incident_id": row.get("incident_id"), "errors": row.get("errors", [])})
    (out / "schema_error_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    files = {}
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        files[path.relative_to(out).as_posix()] = {"sha256": sha256(path), "bytes": path.stat().st_size}
    artifact_manifest = {
        "artifact_schema": "localization-weak-patch-run-v1",
        "kaggle_kernel": "chamsdl/idp-qwen3-localization-weak-patch-v1",
        "kaggle_kernel_url": "https://www.kaggle.com/code/chamsdl/idp-qwen3-localization-weak-patch-v1",
        "model": manifest.get("model"), "revision": manifest.get("revision"),
        "supervision": "weak_patch_file_overlap", "expert_validated": False,
        "causal_validated": False, "human_reviewed": False,
        "validation_metrics_file": "evaluation/weak_patch_metrics.json",
        "schema_error_audit_file": "schema_error_audit.json",
        "files": files,
    }
    (out / "artifact_manifest.json").write_text(json.dumps(artifact_manifest, indent=2), encoding="utf-8")
    return artifact_manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    print(json.dumps(collect(args.out), indent=2))
