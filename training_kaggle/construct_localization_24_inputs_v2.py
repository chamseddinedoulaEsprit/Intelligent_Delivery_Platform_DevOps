"""Create v2 prompt-bounded inputs from the immutable v1 requests only."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

MODEL = "Qwen/Qwen3-4B-Instruct-2507"
REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
SEED = 20261010
MAX_CANDIDATES = 4
MAX_EXCERPT_TOKENS = 128
MAX_TRACE_TOKENS = 640
MAX_TEST_TOKENS = 64
MAX_PROMPT_TOKENS = 4096
MIN_EVALUABLE = 12
PROMPT_B_SHA256 = "119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8"
CHAT_TEMPLATE_SHA256 = "64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326"
V1_INPUTS_SHA256 = "1e13f22d4e66ed65a5d811b156144f8483ba5bc4622ff098dad31560ec8f2147"
V1_MANIFEST_SHA256 = "fde18e4686778b1e2ef3616bda1744025314b30f3047ccb6495d915d9fef7162"
ADDENDUM_3_SHA256 = "d779853ee72138d4a63cff82c69fdb63874c2714900740de3ffdb4eb889d1c13"
NOTICE = (
    "Input truncation policy: at most 4 source candidates; each source excerpt is capped at 128 tokens; "
    "the stack trace is capped at 640 tokens by retaining its head and tail; failing test identifiers "
    "are capped at 64 tokens by retaining whole identifiers in input order. Explicit truncation markers "
    "and omitted-test counts are provided; omitted content is unavailable to the model."
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_messages(request: dict, system_b: str):
    allowed_files = sorted({c["file"] for c in request["tool_outputs"]["candidates"]})
    allowed_evidence = sorted({e["id"] for e in request["evidence"]})
    request_json = json.dumps(request, ensure_ascii=False, sort_keys=True)
    user_content = (
        "AUTHORIZED CANDIDATE FILES (choose only from this list):\n"
        + json.dumps(allowed_files, ensure_ascii=False)
        + "\nPERMITTED EVIDENCE IDS (cite only IDs from this list):\n"
        + json.dumps(allowed_evidence, ensure_ascii=False)
        + "\nREQUEST JSON:\n" + request_json
    )
    return request_json, user_content, [
        {"role": "system", "content": system_b},
        {"role": "user", "content": user_content},
    ]


def _json_array_end(text: str, start: int) -> int:
    depth = 0
    quoted = escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("unterminated JSON array")


def measure(request: dict, system_b: str, tokenizer) -> dict:
    request_json, user_content, messages = make_messages(request, system_b)
    rendered = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    offsets = tokenizer(rendered, return_offsets_mapping=True, add_special_tokens=False)["offset_mapping"]
    if offsets and isinstance(offsets[0], list):
        offsets = offsets[0]
    ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True)
    if hasattr(ids, "keys") and "input_ids" in ids:
        ids = ids["input_ids"]
    if hasattr(ids, "tolist"):
        ids = ids.tolist()
    if ids and isinstance(ids[0], list):
        ids = ids[0]
    if len(ids) != len(offsets):
        raise AssertionError((len(ids), len(offsets)))

    sys_start = rendered.find(system_b)
    user_start = rendered.find(user_content)
    if sys_start < 0 or user_start < 0:
        raise AssertionError("chat template content span missing")
    req_start = user_start + user_content.find(request_json)
    trace = next(e["content"] for e in request["evidence"] if e.get("source") == "local_reproduction_trace")
    trace_lit = json.dumps(trace, ensure_ascii=False)
    trace_rel = request_json.find(trace_lit)
    tests_key = request_json.find('"failing_tests":')
    tests_start = request_json.find("[", tests_key)
    tests_end = _json_array_end(request_json, tests_start)
    if trace_rel < 0 or tests_start < 0:
        raise AssertionError("trace/test span missing")

    spans = {
        "instruction_b": [sys_start, sys_start + len(system_b)],
        "trace": [req_start + trace_rel, req_start + trace_rel + len(trace_lit)],
        "test_evidence": [req_start + tests_start, req_start + tests_end],
        "candidate_excerpts": [],
    }
    cursor = 0
    for ev in request["evidence"]:
        if ev.get("source") == "buggy_source_excerpt":
            lit = json.dumps(ev["content"], ensure_ascii=False)
            rel = request_json.find(lit, cursor)
            if rel < 0:
                raise AssertionError("candidate excerpt span missing")
            spans["candidate_excerpts"].append({
                "file": ev["file"],
                "span": [req_start + rel, req_start + rel + len(lit)],
            })
            cursor = rel + len(lit)

    counts = {"instruction_b": 0, "trace": 0, "test_evidence": 0, "candidate_excerpts": 0, "rest": 0}
    excerpt_counts = {}
    for a, b in offsets:
        hits = []
        if a == b:
            counts["rest"] += 1
            continue
        for key in ("instruction_b", "trace", "test_evidence"):
            x, y = spans[key]
            if a >= x and b <= y:
                hits.append(key)
        for item in spans["candidate_excerpts"]:
            x, y = item["span"]
            if a >= x and b <= y:
                hits.append(item["file"])
        if len(hits) == 1:
            hit = hits[0]
            if hit in counts:
                counts[hit] += 1
            else:
                counts["candidate_excerpts"] += 1
                excerpt_counts[hit] = excerpt_counts.get(hit, 0) + 1
        else:
            counts["rest"] += 1
    if sum(counts.values()) != len(ids):
        raise AssertionError("component counts do not sum to full prompt")
    return {"counts": counts, "excerpt_counts": excerpt_counts, "total": len(ids)}


def _decode_window(ids, keep: int, tokenizer, mode: str, marker: str) -> str:
    if keep >= len(ids):
        return tokenizer.decode(ids, skip_special_tokens=True)
    if mode == "center":
        left = keep // 2
        right = keep - left
        start = max(0, (len(ids) - keep) // 2)
        selected = ids[start:start + keep]
        return tokenizer.decode(selected, skip_special_tokens=True) + "\n" + marker
    left = (keep + 1) // 2
    right = keep - left
    head = tokenizer.decode(ids[:left], skip_special_tokens=True) if left else ""
    tail = tokenizer.decode(ids[-right:], skip_special_tokens=True) if right else ""
    return head + "\n" + marker + "\n" + tail


def _largest_fitting_window(request, system_b, tokenizer, target_kind, target_file, original, cap, mode, marker):
    ids = tokenizer.encode(original, add_special_tokens=False)
    low, high = 0, len(ids)
    best = marker
    def set_value(text):
        if target_kind == "trace":
            next(e for e in request["evidence"] if e.get("source") == "local_reproduction_trace")["content"] = text
        else:
            next(e for e in request["evidence"] if e.get("source") == "buggy_source_excerpt" and e["file"] == target_file)["content"] = text
    while low <= high:
        mid = (low + high) // 2
        value = _decode_window(ids, mid, tokenizer, mode, marker)
        set_value(value)
        counts = measure(request, system_b, tokenizer)
        component = counts["counts"]["trace"] if target_kind == "trace" else counts["excerpt_counts"].get(target_file, 0)
        if component <= cap:
            best = value
            low = mid + 1
        else:
            high = mid - 1
    set_value(best)
    counts = measure(request, system_b, tokenizer)
    component = counts["counts"]["trace"] if target_kind == "trace" else counts["excerpt_counts"].get(target_file, 0)
    while component > cap and high >= 0:
        high -= 1
        value = _decode_window(ids, max(0, high), tokenizer, mode, marker)
        set_value(value)
        counts = measure(request, system_b, tokenizer)
        component = counts["counts"]["trace"] if target_kind == "trace" else counts["excerpt_counts"].get(target_file, 0)
    if component > cap:
        raise AssertionError(f"could not enforce {target_kind} cap {cap}")
    return component


def prepare_case(original: dict, meta: dict, rng: random.Random, system_b: str, tokenizer) -> tuple[dict, dict]:
    req = json.loads(json.dumps(original))
    original_tests = list(req["context"].get("failing_tests", []))
    all_candidates = {c["file"]: c for c in req["tool_outputs"]["candidates"]}
    selected_paths = meta["candidate_paths_before_shuffle"][:MAX_CANDIDATES]
    if any(path not in all_candidates for path in selected_paths):
        raise ValueError(f"manifest candidate paths missing for {meta['incident_id']}")
    selected = [all_candidates[p] for p in selected_paths]
    rng.shuffle(selected)
    selected_set = {c["file"] for c in selected}
    req["tool_outputs"]["candidates"] = selected
    req["evidence"] = [e for e in req["evidence"] if e.get("source") == "local_reproduction_trace" or e.get("file") in selected_set]

    # Retain a whole, ordered prefix of test identifiers under the serialized-array token cap.
    kept_tests = []
    for test_name in original_tests:
        proposal = kept_tests + [test_name]
        if len(tokenizer.encode(json.dumps(proposal, ensure_ascii=False), add_special_tokens=False)) > MAX_TEST_TOKENS:
            break
        kept_tests = proposal
    req["context"]["failing_tests"] = kept_tests
    omitted_tests = len(original_tests) - len(kept_tests)

    truncated = []
    # Clip source excerpts to the exact in-prompt component cap, centered on the v1 excerpt center.
    for path in selected_paths:
        ev = next(e for e in req["evidence"] if e.get("source") == "buggy_source_excerpt" and e["file"] == path)
        original_excerpt = ev["content"]
        if measure(req, system_b, tokenizer)["excerpt_counts"].get(path, 0) > MAX_EXCERPT_TOKENS:
            _largest_fitting_window(req, system_b, tokenizer, "excerpt", path, original_excerpt,
                                    MAX_EXCERPT_TOKENS, "center", "// [SOURCE EXCERPT TRUNCATED AROUND CENTER]")
            truncated.append("candidate_excerpts")

    trace_ev = next(e for e in req["evidence"] if e.get("source") == "local_reproduction_trace")
    original_trace = trace_ev["content"]
    if measure(req, system_b, tokenizer)["counts"]["trace"] > MAX_TRACE_TOKENS:
        _largest_fitting_window(req, system_b, tokenizer, "trace", None, original_trace,
                                MAX_TRACE_TOKENS, "head_tail", "[TRACE MIDDLE OMITTED BY 640-TOKEN CAP]")
        truncated.append("trace")
    if omitted_tests:
        truncated.append("test_evidence")

    # Re-key evidence to the exact retained content; keep candidate links valid.
    incident = req["incident_id"]
    trace_ev = next(e for e in req["evidence"] if e.get("source") == "local_reproduction_trace")
    new_trace_id = "ev-trace-" + sha((incident + "\0" + trace_ev["content"]).encode())[:20]
    old_trace_id = req["context"].get("error_trace_evidence_id")
    trace_ev["id"] = new_trace_id
    req["context"]["error_trace_evidence_id"] = new_trace_id
    excerpt_by_file = {e["file"]: e for e in req["evidence"] if e.get("source") == "buggy_source_excerpt"}
    for candidate in req["tool_outputs"]["candidates"]:
        ev = excerpt_by_file[candidate["file"]]
        ev["id"] = "ev-code-" + sha((incident + "\0" + candidate["file"] + "\0" + ev["content"]).encode())[:20]
        candidate["evidence_id"] = ev["id"]
    req["context"]["omitted_failing_test_count"] = omitted_tests
    req["context"]["input_truncation"] = {
        "notice": NOTICE,
        "components_truncated": sorted(set(truncated)),
    }
    measured = measure(req, system_b, tokenizer)
    detail = {
        "incident_id": incident,
        "candidate_count_source_files": len(selected),
        "candidate_paths_before_shuffle": selected_paths,
        "candidate_paths_after_shuffle": [c["file"] for c in selected],
        "omitted_failing_test_count": omitted_tests,
        "truncated_components": sorted(set(truncated)),
        "component_tokens": measured["counts"],
        "excerpt_component_tokens_by_file": measured["excerpt_counts"],
        "prompt_tokens": measured["total"],
        "prompt_status": "eligible_length" if measured["total"] <= MAX_PROMPT_TOKENS else "non_evaluable_prompt_too_long",
    }
    if measured["counts"]["trace"] > MAX_TRACE_TOKENS or measured["counts"]["test_evidence"] > MAX_TEST_TOKENS:
        raise AssertionError(f"component cap violation: {incident} {detail}")
    if any(n > MAX_EXCERPT_TOKENS for n in measured["excerpt_counts"].values()):
        raise AssertionError(f"excerpt cap violation: {incident} {detail}")
    return req, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1-inputs", type=Path, required=True)
    ap.add_argument("--v1-manifest", type=Path, required=True)
    ap.add_argument("--system-prompt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    from transformers import AutoTokenizer
    if sha(args.v1_inputs.read_bytes()) != V1_INPUTS_SHA256:
        raise ValueError("v1 inputs SHA mismatch")
    if sha(args.v1_manifest.read_bytes()) != V1_MANIFEST_SHA256:
        raise ValueError("v1 manifest SHA mismatch")
    system_b = args.system_prompt.read_text(encoding="utf-8")
    if sha(system_b.encode("utf-8")) != PROMPT_B_SHA256:
        raise ValueError("prompt B SHA mismatch")
    originals = [json.loads(s) for s in args.v1_inputs.read_text(encoding="utf-8").splitlines() if s]
    old_manifest = json.loads(args.v1_manifest.read_text(encoding="utf-8"))
    if len(originals) != 24 or len(old_manifest["cases"]) != 24:
        raise ValueError("expected the complete frozen v1 cohort")
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    if sha(str(tokenizer.chat_template).encode("utf-8")) != CHAT_TEMPLATE_SHA256:
        raise ValueError("chat template SHA mismatch")
    rng = random.Random(SEED)
    requests, records = [], []
    for original, meta in zip(originals, old_manifest["cases"]):
        if original["incident_id"] != meta["incident_id"]:
            raise ValueError("v1 row/manifest order mismatch")
        req, detail = prepare_case(original, meta, rng, system_b, tokenizer)
        requests.append(req)
        records.append(detail)
    eligible = sum(x["prompt_tokens"] <= MAX_PROMPT_TOKENS and x["candidate_count_source_files"] >= 3 for x in records)
    process = {
        "schema": "localization-24-inputs-v2-construction-check-v1",
        "status": "ready_to_freeze" if eligible >= MIN_EVALUABLE else "threshold_failed_do_not_freeze",
        "rows": len(requests), "evaluable_by_pre_reference_criteria": eligible,
        "minimum_evaluable": MIN_EVALUABLE, "references_opened": False,
        "patches_opened": False, "bm25_used": False,
        "model_weights_loaded": False, "model_evaluation_performed": False,
        "cases": records,
    }
    args.out.mkdir(parents=True, exist_ok=False)
    process_path = args.out / "construction_check.json"
    process_path.write_text(json.dumps(process, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if eligible < MIN_EVALUABLE:
        print(json.dumps(process, ensure_ascii=False, indent=2))
        return
    input_path = args.out / "inputs.jsonl"
    input_path.write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in requests), encoding="utf-8")
    manifest = {
        "schema": "localization-24-inputs-v2", "model": MODEL, "revision": REVISION,
        "seed": SEED, "max_source_candidates": MAX_CANDIDATES,
        "max_excerpt_component_tokens": MAX_EXCERPT_TOKENS,
        "max_trace_component_tokens": MAX_TRACE_TOKENS,
        "max_test_evidence_tokens": MAX_TEST_TOKENS,
        "max_prompt_tokens": MAX_PROMPT_TOKENS, "minimum_evaluable": MIN_EVALUABLE,
        "prompt_b_sha256": PROMPT_B_SHA256, "chat_template_sha256": CHAT_TEMPLATE_SHA256,
        "v1_inputs_sha256": V1_INPUTS_SHA256, "v1_manifest_sha256": V1_MANIFEST_SHA256,
        "construction_addendum_3_sha256": ADDENDUM_3_SHA256,
        "inputs_sha256": sha(input_path.read_bytes()), "rows": len(requests),
        "evaluable_by_pre_reference_criteria": eligible,
        "references_opened": False, "patches_opened": False, "bm25_used": False,
        "model_weights_loaded": False, "model_evaluation_performed": False,
        "cases": records,
    }
    manifest_path = args.out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": process["status"], "rows": len(requests), "eligible": eligible,
                      "inputs_sha256": manifest["inputs_sha256"], "cases": records}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
