"""Create a patch-free, version-checked reproduction queue from a holdout reservation."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


EXPECTED_REVISION = "8c16da8230843cdc918eaf4ddb449637f02b83c6"
EXPECTED_PROJECTS = {"Compress": 8, "Jsoup": 8, "Time": 8}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reservation", type=Path, required=True)
    parser.add_argument("--defects4j-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    reservation_bytes = args.reservation.read_bytes()
    reservation = json.loads(reservation_bytes)
    repo = args.defects4j_root.resolve()
    git = subprocess.run(["git", "-c", f"safe.directory={repo.as_posix()}", "-C", str(repo), "rev-parse", "HEAD"],
                         check=True, text=True, capture_output=True).stdout.strip()
    if git != EXPECTED_REVISION or reservation.get("source_revision") != EXPECTED_REVISION:
        raise RuntimeError(f"Defects4J revision mismatch: repo={git}, reservation={reservation.get('source_revision')}")
    if reservation.get("model_evaluated") is not False or reservation.get("must_not_train") is not True:
        raise RuntimeError("Reservation is not a fresh, training-excluded holdout")

    counts: dict[str, int] = {}
    rows, trigger_sources = [], []
    for item in reservation.get("cases", []):
        project, bug = item["project"], str(item["bug_id"])
        incident = f"{project}-{bug}"
        if item.get("split") != "new_test" or item.get("labels_inspected") is not False:
            raise RuntimeError(f"Holdout state changed for {incident}")
        trigger_path = repo / "framework" / "projects" / project / "trigger_tests" / bug
        raw = trigger_path.read_bytes()
        tests = [line.removeprefix("--- ").strip() for line in raw.decode("utf-8", errors="replace").splitlines()
                 if line.startswith("--- ") and line[4:].strip()]
        if not tests:
            raise RuntimeError(f"No official trigger test IDs found for {incident}")
        counts[project] = counts.get(project, 0) + 1
        rows.append({
            "sample_id": incident,
            "repository_id": project,
            "source_revision": EXPECTED_REVISION,
            "split": "new_test",
            "upstream_record": {"bug.id": bug},
            "input": {"task": "fault_localization", "context": {"failing_tests": tests}},
            "trigger_tests_sha256": digest(raw),
            "labels_inspected": False,
            "training_approved": False,
        })
        trigger_sources.append({"incident_id": incident, "trigger_tests_path": trigger_path.relative_to(repo).as_posix(),
                                "sha256": digest(raw), "trigger_test_count": len(tests)})
    if counts != EXPECTED_PROJECTS or len(rows) != 24:
        raise RuntimeError(f"Unexpected reservation population: {counts}")

    old_validation = args.reservation.parent.parent / "defects4j-validation-evidence-v1" / "validation-inputs.jsonl"
    old_test_ids = set()
    if old_validation.is_file():
        for line in old_validation.read_text(encoding="utf-8").splitlines():
            if line.strip():
                old_test_ids.add(json.loads(line)["incident_id"])
    overlap = sorted(old_test_ids.intersection(row["sample_id"] for row in rows))
    if overlap:
        raise RuntimeError(f"New holdout overlaps prior validation IDs: {overlap}")

    args.out.mkdir(parents=True, exist_ok=False)
    queue_path = args.out / "reproduction_queue.jsonl"
    queue_bytes = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode("utf-8")
    queue_path.write_bytes(queue_bytes)
    manifest = {
        "schema": "defects4j-new-holdout-reproduction-queue-v1",
        "reservation_sha256": digest(reservation_bytes),
        "source_revision": EXPECTED_REVISION,
        "defects4j_checkout_revision": git,
        "queue_sha256": digest(queue_bytes),
        "rows": len(rows), "project_counts": counts,
        "old_validation_id_overlap": overlap,
        "trigger_tests": trigger_sources,
        "labels_opened": False,
        "patches_opened": False,
        "model_evaluated": False,
        "training_approved": False,
        "status": "ready_for_bounded_local_reproduction",
    }
    manifest_path = args.out / "manifest.json"
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest_path.write_bytes(manifest_bytes)
    print(json.dumps({"queue": str(queue_path), "manifest": str(manifest_path),
                      "rows": len(rows), "project_counts": counts,
                      "queue_sha256": digest(queue_bytes), "manifest_sha256": digest(manifest_bytes),
                      "old_validation_overlap": overlap}, ensure_ascii=False))


if __name__ == "__main__":
    main()
