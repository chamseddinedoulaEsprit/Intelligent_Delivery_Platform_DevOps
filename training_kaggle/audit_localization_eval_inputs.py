"""Audit split/input separation and freeze hashes without running inference."""
import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "training_kaggle" / "datasets" / "defects4j-validation-evidence-v1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    inputs_path = args.dataset_dir / "validation-inputs.jsonl"
    packets_path = args.dataset_dir / "review_packets.jsonl"
    inputs, packets = read_jsonl(inputs_path), read_jsonl(packets_path)
    packet_by_id = {p.get("sample_id"): p for p in packets}
    checks = []
    for row in inputs:
        packet = packet_by_id.get(row.get("incident_id", "").replace("defects4j-", "", 1))
        # Current exports use the sample id as `defects4j-{project}-{bug}`.
        if packet is None:
            packet = packet_by_id.get("defects4j-" + row.get("incident_id", ""))
        if packet is None:
            raise SystemExit(f"No review packet for {row.get('incident_id')}")
        ref_keys = set(packet.get("reference", {}))
        prompt_keys = set(row)
        checks.append({
            "incident_id": row.get("incident_id"),
            "input_matches_review_packet": row == packet.get("input"),
            "reference_fields_absent_from_top_level_input": not bool(ref_keys & prompt_keys),
            "patch_reference_fields": sorted(ref_keys),
            "target_files_injected_as_top_level_fields": bool(
                {"patch_touched_files", "target_files", "ground_truth_files"} & prompt_keys
            ),
        })
    report = {
        "schema": "localization-eval-input-audit-v1",
        "inference_run": False,
        "dataset": str(args.dataset_dir.relative_to(ROOT)).replace("\\", "/"),
        "input_count": len(inputs),
        "review_packet_count": len(packets),
        "all_inputs_match_review_packets": all(c["input_matches_review_packet"] for c in checks),
        "all_reference_keys_separate": all(c["reference_fields_absent_from_top_level_input"] for c in checks),
        "no_target_fields_injected": all(not c["target_files_injected_as_top_level_fields"] for c in checks),
        "caveat": "Structural separation only; does not prove what an Ollama server received. Candidate paths may independently overlap patch paths.",
        "sha256": {
            "validation_inputs": sha256(inputs_path),
            "review_packets": sha256(packets_path),
        },
        "cases": checks,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "cases"}, indent=2))
    if not (report["all_inputs_match_review_packets"] and report["all_reference_keys_separate"] and report["no_target_fields_injected"]):
        raise SystemExit("Input/reference separation audit failed")


if __name__ == "__main__":
    main()
