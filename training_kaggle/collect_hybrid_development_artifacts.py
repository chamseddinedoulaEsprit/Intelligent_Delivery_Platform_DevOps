"""Verify downloaded Kaggle archive and report development measurements only."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path, PurePosixPath


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(source, out):
    archive = source / "hybrid-development-evidence.zip"
    declared = json.loads((source / "archive_sha256.json").read_text())
    if digest(archive) != declared[archive.name]:
        raise ValueError("Downloaded archive hash mismatch")
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as zipped:
        listing = json.loads(zipped.read("exported_sha256.json"))
        for name, expected in listing.items():
            relative = PurePosixPath(name)
            if relative.is_absolute() or ".." in relative.parts or "\\" in name or ":" in name:
                raise ValueError("Unsafe archive entry")
            raw = zipped.read(name)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("Entry hash mismatch: " + name)
            dest = out.joinpath(*relative.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        (out / "exported_sha256.json").write_text(json.dumps(listing, indent=2))
    attempts_file = out / "results/attempts.json"
    measurements_file = out / "results/measurement.json"
    attempts = json.loads(attempts_file.read_text()) if attempts_file.exists() else {}
    measurements = json.loads(measurements_file.read_text()) if measurements_file.exists() else {}
    failures = []
    for row in attempts.get("attempts", []):
        if row["project"] not in ("Codec", "Csv", "Gson"):
            raise ValueError("Sealed or unexpected project in reproduction")
        if row["status"] != "reproduced":
            failures.append({"incident_id": row["incident_id"], "status": row["status"],
                             "failure_stage": row.get("failure_stage")})
    if measurements:
        assert digest(out / "results/development-inputs.jsonl") == measurements["inputs_sha256"]
    report = {"archive_sha256": digest(archive), "archive_entries_verified": len(listing),
              "measurements_available": bool(measurements),
              "cases": [{key: row.get(key) for key in ("incident_id", "prompt_tokens", "prompt_status",
                         "candidate_count_source_files", "empty_trace_centered_excerpts", "empty_excerpts")}
                        for row in measurements.get("cases", [])],
              "failures": failures, "replacements": attempts.get("replacements", []),
              "generation_executed": False, "sealed_cohort_processed": False,
              "status": "prototype"}
    (out / "verified-summary.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    main(args.source, args.out)
