"""Single frozen HF inference run for the approved localization v2 cohort."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import random
import sys
import time
import traceback
import zipfile
from pathlib import Path


MODEL = "Qwen/Qwen3-4B-Instruct-2507"
REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
INPUT_SHA256 = "3dafe581e113476d971bb554236417ce4a9cf6dad0a62cefe1bebb370538235d"
FREEZE_MANIFEST_SHA256 = "45beb9dea0de6f25f11e104b63dc5484d617da1d707ebcecdbeabea9e6c6a74c"
EVALUATION_ADDENDUM_4_SHA256 = "57ca262153df0a3d104f270cde564ea7a0cf7453a441f12dc8df769302493a84"
PROMPT_B_SHA256 = "119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8"
CHAT_TEMPLATE_SHA256 = "64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326"
MAX_PROMPT_TOKENS = 4096
MAX_NEW_TOKENS = 512
SEED = 42


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def discover_input(input_root: Path) -> Path:
    matches = [p for p in input_root.rglob("test-inputs.jsonl") if sha256_file(p) == INPUT_SHA256]
    if len(matches) != 1:
        raise RuntimeError(f"Expected exactly one frozen test-input file by SHA256; found {len(matches)}")
    return matches[0]


def load_inputs(path: Path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != 24 or len({r.get("incident_id") for r in rows}) != 24:
        raise RuntimeError(f"Expected 24 unique frozen incidents, got {len(rows)}")
    expected_projects = {"Compress": 8, "Jsoup": 8, "Time": 8}
    actual = {}
    for row in rows:
        incident = row.get("incident_id", "")
        project = incident.rsplit("-", 1)[0]
        actual[project] = actual.get(project, 0) + 1
        if row.get("task") != "fault_localization":
            raise RuntimeError(f"Unexpected task in {incident}")
        if any(k in row for k in ("weak_target_files", "patch_touched_files", "patch", "reference", "label")):
            raise RuntimeError(f"Oracle-like field visible in input: {incident}")
        candidates = row.get("tool_outputs", {}).get("candidates", [])
        files = [c.get("file") for c in candidates]
        if len(files) < 3 or len(files) != len(set(files)):
            raise RuntimeError(f"Candidate list is not >=3 distinct paths for {incident}")
        evidence_ids = {e.get("id") for e in row.get("evidence", [])}
        if any(not c.get("evidence_id") or c["evidence_id"] not in evidence_ids for c in candidates):
            raise RuntimeError(f"Invalid candidate/evidence link for {incident}")
    if actual != expected_projects:
        raise RuntimeError(f"Unexpected project allocation: {actual}")
    return rows


def stop_reason(completion_ids, eos_token_id: int, limit: int) -> str:
    if completion_ids and int(completion_ids[-1]) == int(eos_token_id):
        return "eos"
    if len(completion_ids) >= limit:
        return "max_new_tokens"
    return "other_stopping_criteria"


def sha_manifest(root: Path):
    entries = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name not in {"output_hashes.json", "run_bundle.zip"}:
            entries.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                            "sha256": sha256_file(path)})
    return entries


def run(input_root: Path, output_root: Path, asset_root: Path) -> Path:
    sys.path.insert(0, str(asset_root))
    import torch
    from huggingface_hub import model_info
    from jsonschema import Draft7Validator
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed
    from model_workflow.localization_guard import guard_localization_response
    from training_kaggle.evaluate_localization_hf_conditions import (
        RESPONSE_SCHEMA, SYSTEM_B, make_messages, json_schema_valid,
    )

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    run_dir = output_root / f"localization-v2-one-shot-{stamp}"
    suffix = 0
    while run_dir.exists():
        suffix += 1
        run_dir = output_root / f"localization-ranking-one-shot-{stamp}-{suffix}"
    run_dir.mkdir(parents=True, exist_ok=False)
    generation_path = run_dir / "generations.jsonl"
    stage = "preflight"
    rows = []
    try:
        source_path = discover_input(input_root)
        source_bytes = source_path.read_bytes()
        if sha256_bytes(source_bytes) != INPUT_SHA256:
            raise RuntimeError("v2 input SHA mismatch")
        manifests = [p for p in input_root.rglob("input-manifest.json")]
        if len(manifests) != 1 or sha256_file(manifests[0]) != FREEZE_MANIFEST_SHA256:
            raise RuntimeError("Expected the exact frozen v2 input manifest")
        (run_dir / "test-inputs.jsonl").write_bytes(source_bytes)
        (run_dir / "input-manifest.json").write_bytes(manifests[0].read_bytes())
        rows = load_inputs(source_path)

        if not torch.cuda.is_available() or torch.cuda.get_device_name(0) != "Tesla T4":
            raise RuntimeError(f"Expected Kaggle Tesla T4, got {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'no CUDA'}")
        resolved = model_info(MODEL, revision=REVISION).sha
        if resolved != REVISION:
            raise RuntimeError(f"Hub revision mismatch: {resolved}")
        tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
        tokenizer_revision = (getattr(tokenizer, "_commit_hash", None)
                              or getattr(tokenizer, "init_kwargs", {}).get("_commit_hash") or resolved)
        if tokenizer_revision != REVISION:
            raise RuntimeError(f"Tokenizer revision mismatch: {tokenizer_revision}")
        template_hash = sha256_bytes(str(tokenizer.chat_template).encode("utf-8"))
        if template_hash != CHAT_TEMPLATE_SHA256:
            raise RuntimeError(f"Conversation template mismatch: {template_hash}")
        prompt_specs, prompt_lengths = {}, []
        for row in rows:
            messages = make_messages(row, "B")
            ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                return_tensors="pt")
            length = int(ids.shape[-1])
            prompt_lengths.append({"incident_id": row["incident_id"], "prompt_tokens": length})
            if length > MAX_PROMPT_TOKENS:
                raise RuntimeError(f"Prompt {row['incident_id']} is {length}>{MAX_PROMPT_TOKENS}; refusing truncation")
            prompt_specs[row["incident_id"]] = (messages, ids)
        write_json(run_dir / "prompt_lengths.json", prompt_lengths)
        if sha256_bytes(SYSTEM_B.encode("utf-8")) != PROMPT_B_SHA256:
            raise RuntimeError("Condition B prompt hash mismatch")

        generation_config = {
            "schema": "localization-v2-one-shot-run-v1", "model": MODEL,
            "requested_revision": REVISION, "resolved_revision": resolved,
            "tokenizer_revision": tokenizer_revision, "gpu": torch.cuda.get_device_name(0),
            "input_sha256": sha256_bytes(source_bytes), "freeze_manifest_sha256": FREEZE_MANIFEST_SHA256,
            "prompt_b_sha256": sha256_bytes(SYSTEM_B.encode("utf-8")),
            "conversation_template_sha256": template_hash,
            "seed": SEED, "temperature": 0.0, "do_sample": False, "num_beams": 1,
            "max_prompt_tokens": MAX_PROMPT_TOKENS, "max_new_tokens": MAX_NEW_TOKENS,
            "truncation": False,
            "quantization": {"load_in_4bit": True, "quant_type": "nf4", "double_quant": True,
                             "bnb_compute_dtype": "float16", "model_dtype": "float16",
                             "attn_implementation": "eager"},
            "jsonschema_version": importlib.metadata.version("jsonschema"),
            "rows": len(rows), "project_counts": {p: sum(r["incident_id"].startswith(p + "-") for r in rows)
                                                   for p in ("Compress", "Jsoup", "Time")},
            "evaluation_addendum_4_sha256": EVALUATION_ADDENDUM_4_SHA256,
            "adapter_loaded": False, "references_attached": False,
        }
        write_json(run_dir / "run_config.json", generation_config)
        write_json(run_dir / "prompt_templates.json", {"system_B": SYSTEM_B,
                   "user_format": "AUTHORIZED CANDIDATE FILES + PERMITTED EVIDENCE IDS + REQUEST JSON",
                   "response_schema": RESPONSE_SCHEMA})

        bnb_config = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                        bnb_4bit_use_double_quant=True,
                                        bnb_4bit_compute_dtype=torch.float16)
        stage = "model_load"
        model = AutoModelForCausalLM.from_pretrained(
            MODEL, revision=REVISION, quantization_config=bnb_config,
            device_map={"": 0}, torch_dtype=torch.float16, attn_implementation="eager")
        actual_model_revision = getattr(model.config, "_commit_hash", None)
        if actual_model_revision != REVISION:
            raise RuntimeError(f"Loaded model revision mismatch: {actual_model_revision}")
        set_seed(SEED)
        model.eval()
        (run_dir / "environment.json").write_text(json.dumps({"torch": torch.__version__,
            "transformers": importlib.metadata.version("transformers"),
            "bitsandbytes": importlib.metadata.version("bitsandbytes"),
            "accelerate": importlib.metadata.version("accelerate"),
            "jsonschema": importlib.metadata.version("jsonschema"),
            "gpu": torch.cuda.get_device_name(0)}, indent=2) + "\n", encoding="utf-8")

        stage = "generation"
        with generation_path.open("w", encoding="utf-8", newline="\n") as out:
            for index, request in enumerate(rows, start=1):
                incident = request["incident_id"]
                messages, prompt_cpu = prompt_specs[incident]
                prompt = prompt_cpu.to(model.device)
                with torch.inference_mode():
                    generated = model.generate(input_ids=prompt,
                        attention_mask=torch.ones_like(prompt), do_sample=False,
                        num_beams=1, max_new_tokens=MAX_NEW_TOKENS,
                        pad_token_id=tokenizer.eos_token_id)
                completion = generated[0, prompt.shape[-1]:].detach().cpu().tolist()
                reason = stop_reason(completion, tokenizer.eos_token_id, MAX_NEW_TOKENS)
                raw = tokenizer.decode(completion, skip_special_tokens=True)
                raw_with_special = tokenizer.decode(completion, skip_special_tokens=False)
                try:
                    parsed = json.loads(raw)
                    parse_error = None
                except (TypeError, ValueError) as exc:
                    parsed, parse_error = None, f"{type(exc).__name__}: {exc}"
                schema_ok, schema_errors = json_schema_valid(parsed, Draft7Validator)
                guard = guard_localization_response(raw, request)
                record = {
                    "index": index, "incident_id": incident,
                    "request_sha256": sha256_bytes(json.dumps(request, ensure_ascii=False,
                        sort_keys=True, separators=(",", ":")).encode("utf-8")),
                    "prompt_sha256": sha256_bytes(tokenizer.apply_chat_template(messages, tokenize=False,
                        add_generation_prompt=True).encode("utf-8")),
                    "prompt_tokens": int(prompt_cpu.shape[-1]),
                    "generated_tokens": len(completion), "generated_token_ids": completion,
                    "max_new_tokens": MAX_NEW_TOKENS, "stop_reason": reason,
                    "ended_with_eos": bool(completion and completion[-1] == tokenizer.eos_token_id),
                    "reached_new_token_limit": len(completion) >= MAX_NEW_TOKENS,
                    "raw_response": raw, "raw_completion_with_special_tokens": raw_with_special,
                    "raw_response_sha256": sha256_bytes(raw.encode("utf-8")),
                    "parsed": parsed, "parse_error": parse_error,
                    "json_schema_valid": schema_ok, "schema_errors": schema_errors,
                    "guard_accepted": bool(guard["accepted"]),
                    "rejected_by_guard": not bool(guard["accepted"]),
                    "guard_reasons": guard["errors"], "guard_response": guard["response"],
                    "model_abstained": bool(schema_ok and parsed.get("status") == "insufficient_evidence"),
                }
                out.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                out.flush()
                print(f"{index}/24 {incident}: tokens={len(completion)} stop={reason} guard={guard['accepted']}", flush=True)
                if parsed is not None and parsed.get("authorizes_execution") is not False:
                    raise RuntimeError(f"Fatal guard condition: authorizes_execution violation on {incident}")
                if not guard["accepted"] and parsed is not None:
                    allowed = {c["file"] for c in request["tool_outputs"]["candidates"]}
                    proposed = parsed.get("ranked_files", [])
                    if isinstance(proposed, list) and not set(x for x in proposed if isinstance(x, str)) <= allowed:
                        raise RuntimeError(f"Fatal guard condition: unallowed file was not rejected on {incident}")
        stage = "complete"
        write_json(run_dir / "execution_status.json", {"status": "complete", "rows_generated": 24})
        return run_dir
    except Exception as exc:
        write_json(run_dir / "execution_status.json", {"status": "failed", "stage": stage,
            "error": f"{type(exc).__name__}: {exc}", "traceback": traceback.format_exc(),
            "rows_generated": sum(1 for line in generation_path.read_text(encoding="utf-8").splitlines() if line.strip())
                             if generation_path.exists() else 0})
        raise
    finally:
        hashes = sha_manifest(run_dir)
        write_json(run_dir / "output_hashes.json", {"files": hashes})
        archive = output_root / (run_dir.name + ".zip")
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(run_dir.rglob("*")):
                if path.is_file():
                    zf.write(path, path.relative_to(output_root).as_posix())
        print("ARCHIVE", archive, "SHA256", sha256_file(archive), flush=True)


if __name__ == "__main__":
    asset_root = Path(os.environ.get("IDP_BUNDLE_ROOT", "/kaggle/working"))
    input_root = Path(os.environ.get("IDP_TEST_INPUT_ROOT", "/kaggle/input"))
    output_root = Path(os.environ.get("IDP_EVAL_OUT", "/kaggle/working"))
    result = run(input_root, output_root, asset_root)
    print("RUN_DIR", result, flush=True)

