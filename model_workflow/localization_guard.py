"""Fail-closed validator for profile 2.03 localization model responses.

This module is intentionally not an execution path: it returns a candidate or
an abstention and always keeps automatic execution disabled.
"""
import json

from training_kaggle.evaluate_frozen_localization import validate


EXPECTED_KEYS = {
    "task", "status", "ranked_files", "evidence_ids", "explanation",
    "confidence", "authorizes_execution",
}


def guard_localization_response(raw_response, request):
    """Accept only schema-valid candidates with candidate-linked evidence.

    Invalid JSON, invalid fields, unauthorized files, and missing
    file-specific evidence become a conservative abstention. The guard never
    fabricates evidence IDs or changes a candidate ranking to make it pass.
    """
    answer, errors = validate(raw_response, request)
    errors = list(errors)
    if answer is not None and set(answer) != EXPECTED_KEYS:
        errors.append("unexpected_or_missing_keys")
    if answer is not None and answer.get("status") == "candidate" and not errors:
        citations = set(answer["evidence_ids"])
        candidates_by_file = {}
        for candidate in request["tool_outputs"]["candidates"]:
            candidates_by_file.setdefault(candidate["file"], set()).add(candidate.get("evidence_id"))
        for file_path in answer["ranked_files"]:
            linked_ids = candidates_by_file.get(file_path, set()) - {None}
            if not linked_ids.intersection(citations):
                errors.append("candidate_evidence_not_cited:" + file_path)

    if not errors:
        return {"accepted": True, "errors": [], "response": answer}
    return {
        "accepted": False,
        "errors": errors,
        "response": {
            "task": request["task"],
            "status": "insufficient_evidence",
            "ranked_files": [],
            "evidence_ids": [],
            "explanation": "Réponse rejetée par le garde-fou : schéma ou preuves insuffisants.",
            "confidence": None,
            "authorizes_execution": False,
        },
    }


def guard_json(raw_response, request):
    """Convenience serializer for systems that emit JSON strings downstream."""
    return json.dumps(guard_localization_response(raw_response, request), ensure_ascii=False)
