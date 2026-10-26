"""Build an explicitly weak Defects4J patch-overlap localization corpus.

This corpus is separate from localization-reviewed-v1. A changed file is only
a weak retrieval target; it is not asserted to be the causal fault location.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import SYSTEM, validate

TRAIN_REVIEW = Path("training_kaggle/datasets/localization-answer-review-v2/review_packets.jsonl")
VALIDATION_REVIEW = Path("training_kaggle/datasets/localization-validation-answer-review-v3/review_packets.jsonl")
HELD_OUT_TRAIN_PROJECTS = {"Chart", "Mockito", "JxPath", "Compress", "Jsoup", "Time"}
AMBIGUOUS_REPRODUCTIONS = {"JacksonCore-1", "Lang-8", "Math-2"}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def source_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_row(packet, split, queue_hash):
    incident = packet["input"]["incident_id"]
    candidates = packet["input"].get("tool_outputs", {}).get("candidates", [])
    touched = set(packet.get("reference", {}).get("patch_touched_files", []))
    matched = sorted({c["file"] for c in candidates if c.get("file") in touched})
    # Do not infer negative labels from an absent overlap. Multiple files are
    # excluded because the patch does not supply a ranking among them.
    if len(matched) != 1:
        return None, "no_unique_patch_overlap"
    if incident in AMBIGUOUS_REPRODUCTIONS:
        return None, "ambiguous_reproduction"
    target = matched[0]
    matching_candidates = [c for c in candidates if c.get("file") == target]
    candidate = min(matching_candidates, key=lambda c: c.get("rank", 10**9))
    evidence = packet["input"].get("evidence", [])
    allowed_evidence = {e.get("id") for e in evidence}
    evidence_ids = []
    trace = next((e for e in evidence if e.get("source") in {"official_failure_trace", "local_reproduction"}), None)
    if trace and trace.get("id") in allowed_evidence:
        evidence_ids.append(trace["id"])
    if candidate.get("evidence_id") in allowed_evidence:
        evidence_ids.append(candidate["evidence_id"])
    if not evidence_ids:
        return None, "missing_usable_evidence"

    answer = {
        "task": "fault_localization",
        "status": "candidate",
        "ranked_files": [target],
        "evidence_ids": evidence_ids,
        "explanation": (
            "Ce fichier est une piste parmi les candidats fournis et reliés au test en échec. "
            "La trace confirme l’échec du test, mais ne démontre pas à elle seule la cause."
        ),
        "confidence": None,
        "authorizes_execution": False,
    }
    request = packet["input"]
    errors = validate(json.dumps(answer, ensure_ascii=False), request)[1]
    if errors:
        return None, "invalid_target:" + ",".join(errors)
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": json.dumps(request, ensure_ascii=False, sort_keys=True)},
        {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False, sort_keys=True)},
    ]
    prompt = messages[1]["content"]
    # Keep all oracle material outside the actual messages. The queue hash and
    # patch target provenance support audit without being model-visible.
    audit_license = packet.get("_audit_license", {})
    return {
        "schema_version": "localization-weak-patch-v1",
        "sample_id": packet["sample_id"],
        "family_id": packet["family_id"],
        "repository_id": packet["repository_id"],
        "source_dataset": "Defects4J",
        "source_revision": packet["source_revision"],
        "source_queue_sha256": queue_hash,
        "split": split,
        "task": "fault_localization",
        "messages": messages,
        "supervision_regime": "weak_patch_file_overlap",
        "annotation_provenance": "official_patch_touched_file_intersection_with_precomputed_candidates",
        "weak_target_files": matched,
        "weak_target_candidate_rank": candidate.get("rank"),
        "weak_label_sha256": digest("\n".join(matched)),
        "input_sha256": digest(prompt),
        "causal_validated": False,
        "expert_validated": False,
        "training_approved": False,
        "license_terms_detected": audit_license.get("license_terms_detected", []),
        "license_files": audit_license.get("files", []),
        "license_basis": "license terms detected and source license files retained; not a legal compatibility review",
        "privacy_basis": "automated pattern scan was clear; not a human privacy review",
    }, None


def build(out_dir):
    out = Path(out_dir)
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite existing corpus: {out}")
    root = Path(__file__).resolve().parents[1]
    review_paths = {"train": root / TRAIN_REVIEW, "validation": root / VALIDATION_REVIEW}
    audit_path = root / "training_kaggle/datasets/localization-technical-audit-v9/case_audit.jsonl"
    audit = {row["sample_id"]: row for row in read_jsonl(audit_path)}
    rows = {"train": [], "validation": []}
    exclusions = []
    counters = {k: {"input_rows": 0, "admitted_weak_rows": 0} for k in rows}
    for split, path in review_paths.items():
        queue_hash = source_hash(path)
        packets = read_jsonl(path)
        for packet in packets:
            counters[split]["input_rows"] += 1
            if packet.get("split") != split:
                exclusions.append({"sample_id": packet.get("sample_id"), "reason": "partition_mismatch"})
                continue
            if split == "train" and packet.get("repository_id") in HELD_OUT_TRAIN_PROJECTS:
                exclusions.append({"sample_id": packet["sample_id"], "reason": "held_out_project_in_train"})
                continue
            audit_row = audit.get(packet["sample_id"])
            if not audit_row or audit_row.get("input_sha256") != packet.get("input_sha256"):
                exclusions.append({"sample_id": packet["sample_id"], "reason": "audit_input_hash_mismatch"})
                continue
            license_info = audit_row.get("project_license_evidence", {})
            terms = license_info.get("license_terms_detected", [])
            if not terms:
                exclusions.append({"sample_id": packet["sample_id"], "reason": "no_detected_project_license_terms"})
                continue
            enriched_packet = dict(packet, _audit_license=license_info)
            row, reason = build_row(enriched_packet, split, queue_hash)
            if reason:
                exclusions.append({"sample_id": packet["sample_id"], "reason": reason})
                continue
            rows[split].append(row)
            counters[split]["admitted_weak_rows"] += 1
    train_projects = {r["repository_id"] for r in rows["train"]}
    validation_projects = {r["repository_id"] for r in rows["validation"]}
    if not rows["train"] or not rows["validation"]:
        raise ValueError("Weak corpus requires nonempty train and held-out validation splits")
    if train_projects & validation_projects:
        raise ValueError("Repository leakage across train and validation")
    out.mkdir(parents=True)
    license_manifest = []
    selected_projects = sorted(train_projects | validation_projects)
    for project in selected_projects:
        packets = [p for split, path in review_paths.items() for p in read_jsonl(path)
                   if p["repository_id"] == project and p["sample_id"] in {r["sample_id"] for r in rows[split]}]
        audit_row = audit[packets[0]["sample_id"]]
        files = audit_row.get("project_license_evidence", {}).get("files", [])
        incident = packets[0]["input"]["incident_id"]
        worktree = root / "training_kaggle/datasets/defects4j-reproduction-v3/artifacts" / incident / "worktree"
        for license_file in files:
            rel = Path(*str(license_file["path"]).replace("\\", "/").split("/"))
            source = (worktree / rel).resolve()
            if worktree.resolve() not in source.parents or not source.is_file():
                raise ValueError(f"Missing or unsafe license file for {project}: {rel}")
            actual = source_hash(source)
            if actual != license_file.get("sha256"):
                raise ValueError(f"License file checksum mismatch for {project}: {rel}")
            target = out / "licenses" / project / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            license_manifest.append({"project": project, "source_path": str(rel),
                "corpus_path": target.relative_to(out).as_posix(), "sha256": actual})
    for split, examples in rows.items():
        (out / f"{split}.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in examples), encoding="utf-8")
    (out / "exclusions.json").write_text(json.dumps(exclusions, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "schema_version": "localization-weak-patch-v1",
        "source_dataset": "Defects4J",
        "source_revision": "8c16da8230843cdc918eaf4ddb449637f02b83c6",
        "counts": counters,
        "train_projects": sorted(train_projects),
        "validation_projects": sorted(validation_projects),
        "license_files_copied": license_manifest,
        "excluded_rows": len(exclusions),
        "excluded_reasons": {},
        "selection_rule": "exactly one distinct patched file intersects supplied candidates; no negative labels from absent overlaps",
        "ranking_semantics": "single weak patch-overlap target; not causal ground truth or a human relevance judgment",
        "ambiguous_reproductions_excluded": sorted(AMBIGUOUS_REPRODUCTIONS),
        "expert_validated": False,
        "causal_validated": False,
        "training_approved": False,
        "human_reviewed": False,
        "train_sha256": source_hash(out / "train.jsonl"),
        "validation_sha256": source_hash(out / "validation.jsonl"),
    }
    for item in exclusions:
        reason = item["reason"].split(":", 1)[0]
        manifest["excluded_reasons"][reason] = manifest["excluded_reasons"].get(reason, 0) + 1
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
