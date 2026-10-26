"""Strict checks for the separate weak patch-overlap QLoRA regime."""
import hashlib
import json
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import validate

HELD_OUT_TRAIN_PROJECTS = {"Chart", "Mockito", "JxPath", "Compress", "Jsoup", "Time"}
REQUIRED_SCHEMA = "localization-weak-patch-v1"


def _read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _forbidden_oracle_key(value):
    forbidden = {"reference", "patch_touched_files", "target_metadata", "expected_output"}
    if isinstance(value, dict):
        if forbidden & value.keys():
            return True
        return any(_forbidden_oracle_key(item) for item in value.values())
    if isinstance(value, list):
        return any(_forbidden_oracle_key(item) for item in value)
    return False


def inspect_weak_splits(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != REQUIRED_SCHEMA:
        raise ValueError("Expected explicit localization-weak-patch-v1 manifest")
    if any(manifest.get(key) is not False for key in ("expert_validated", "causal_validated", "training_approved", "human_reviewed")):
        raise ValueError("Weak labels must remain explicitly unreviewed and unvalidated")
    if manifest.get("ranking_semantics") != "single weak patch-overlap target; not causal ground truth or a human relevance judgment":
        raise ValueError("Weak target semantics missing")
    for item in manifest.get("license_files_copied", []):
        license_path = directory / item["corpus_path"]
        if not license_path.is_file() or hashlib.sha256(license_path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Missing or modified source license file: " + item["corpus_path"])
    parts = {}
    seen_ids, seen_families, seen_prompts = set(), set(), set()
    projects = {}
    for split in ("train", "validation"):
        path = directory / f"{split}.jsonl"
        rows = _read(path)
        if not rows:
            raise ValueError("Empty weak localization split: " + split)
        expected_hash = manifest.get(split + "_sha256")
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError("Weak corpus hash mismatch: " + split)
        ids, families, repos = set(), set(), set()
        for row in rows:
            if row.get("schema_version") != REQUIRED_SCHEMA or row.get("split") != split:
                raise ValueError("Weak localization schema/partition mismatch")
            if row.get("source_dataset") != "Defects4J" or not row.get("source_revision"):
                raise ValueError("Defects4J provenance missing")
            if row.get("supervision_regime") != "weak_patch_file_overlap":
                raise ValueError("Wrong weak supervision regime")
            if row.get("annotation_provenance") != "official_patch_touched_file_intersection_with_precomputed_candidates":
                raise ValueError("Weak label provenance missing")
            if row.get("training_approved") is not False or row.get("causal_validated") is not False or row.get("expert_validated") is not False:
                raise ValueError("Weak labels cannot claim approval, causal validity, or expertise")
            if not row.get("license_basis") or not row.get("privacy_basis"):
                raise ValueError("License/privacy scan provenance missing")
            if not row.get("license_terms_detected") or not row.get("license_files"):
                raise ValueError("Project license terms and notices are required")
            for key in ("sample_id", "family_id", "repository_id", "source_queue_sha256", "input_sha256", "weak_label_sha256"):
                if not row.get(key):
                    raise ValueError("Missing " + key)
            if row["sample_id"] in seen_ids or row["sample_id"] in ids:
                raise ValueError("Duplicate weak localization sample")
            ids.add(row["sample_id"])
            if row["family_id"] in seen_families or row["family_id"] in families:
                raise ValueError("Family leakage across weak splits")
            families.add(row["family_id"])
            repos.add(row["repository_id"])
            messages = row.get("messages", [])
            if [m.get("role") for m in messages] != ["system", "user", "assistant"]:
                raise ValueError("Expected one system/user/assistant conversation")
            request = json.loads(messages[1]["content"])
            answer = json.loads(messages[2]["content"])
            if _forbidden_oracle_key(request):
                raise ValueError("Reference metadata leaked into model input")
            if hashlib.sha256(messages[1]["content"].encode("utf-8")).hexdigest() != row["input_sha256"]:
                raise ValueError("Model input hash mismatch")
            errors = validate(messages[2]["content"], request)[1]
            if errors:
                raise ValueError("Weak target violates localization response contract: " + str(errors))
            files = answer["ranked_files"]
            if len(files) != 1 or files != row.get("weak_target_files"):
                raise ValueError("Weak target must contain exactly one unique patch-overlap file")
            if files[0] not in {c["file"] for c in request["tool_outputs"]["candidates"]}:
                raise ValueError("Weak target is outside the candidate list")
            if answer["confidence"] is not None or answer["authorizes_execution"] is not False:
                raise ValueError("Weak target may not invent confidence or authorize execution")
            prompt_hash = row["input_sha256"]
            if prompt_hash in seen_prompts:
                raise ValueError("Duplicate prompt across weak splits")
            seen_prompts.add(prompt_hash)
        if split == "train" and repos & HELD_OUT_TRAIN_PROJECTS:
            raise ValueError("Held-out Defects4J projects found in weak training data")
        seen_ids.update(ids)
        seen_families.update(families)
        projects[split] = repos
        parts[split] = rows
    if projects["train"] & projects["validation"]:
        raise ValueError("Repository leakage across weak train and validation")
    return parts
