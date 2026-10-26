"""Pre-construction checks for matched prompts; never assigns semantic labels."""
import json

FORBIDDEN_MARKERS = ("synthetic", "evidence_removed", "abstention_expected", "masked", "placeholder")


def shape(request):
    return {
        "keys": sorted(request),
        "candidate_paths": [row.get("file") for row in request["tool_outputs"]["candidates"]],
        "candidate_keys": [sorted(row) for row in request["tool_outputs"]["candidates"]],
        "evidence_count": len(request["evidence"]),
        "evidence_ids": [row.get("id") for row in request["evidence"]],
        "evidence_sources": [row.get("source") for row in request["evidence"]],
        "evidence_keys": [sorted(row) for row in request["evidence"]],
        "context_keys": sorted(request["context"]),
        "tool_keys": sorted(request["tool_outputs"]),
    }


def assert_pair(positive, negative, rendered_positive, rendered_negative, encode):
    if shape(positive) != shape(negative):
        raise ValueError("pair_structure_or_slots_differ")
    joined = (rendered_positive + "\n" + rendered_negative).casefold()
    if any(marker in joined for marker in FORBIDDEN_MARKERS):
        raise ValueError("visible_class_marker")
    a, b = len(encode(rendered_positive)), len(encode(rendered_negative))
    if abs(a-b) > max(8, int(max(a, b) * .01)):
        raise ValueError("rendered_prompt_length_mismatch")
    return {"passed": True, "positive_tokens": a, "negative_tokens": b,
            "difference_tokens": abs(a-b), "semantic_indistinguishability_proven": False}
