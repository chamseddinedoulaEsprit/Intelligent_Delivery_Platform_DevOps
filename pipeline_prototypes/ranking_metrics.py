"""Evaluate only independent observed grades; never manufacture relevance."""
import math
import numpy as np


def evaluate_ranking(predicted_ids, observed_grades, k=5):
    if not observed_grades or any(identifier not in observed_grades for identifier in predicted_ids):
        raise ValueError('independent_grade_required_for_every_candidate')
    if len(set(predicted_ids)) != len(predicted_ids) or any(not isinstance(g, (int, float)) or not math.isfinite(g) or g < 0 for g in observed_grades.values()):
        raise ValueError('invalid_candidate_or_grade')
    top = predicted_ids[:k]; grades = [observed_grades[i] for i in top]
    dcg = sum((2 ** grade - 1) / math.log2(i + 2) for i, grade in enumerate(grades))
    ideal = sorted(observed_grades.values(), reverse=True)[:k]
    idcg = sum((2 ** grade - 1) / math.log2(i + 2) for i, grade in enumerate(ideal))
    relevant = [grade > 0 for grade in grades]; total = sum(grade > 0 for grade in observed_grades.values())
    ap = sum(sum(relevant[:i + 1]) / (i + 1) for i, flag in enumerate(relevant) if flag) / min(total, k) if total else 0.0
    return {'ndcg_at_k': dcg / idcg if idcg else 0., 'average_precision_at_k': ap,
            'mrr_at_k': next((1 / (i + 1) for i, flag in enumerate(relevant) if flag), 0.),
            'precision_at_k': sum(relevant) / len(top) if top else 0.,
            'top1_observed_relevance': bool(relevant[0]) if relevant else False,
            'warning': 'relevance is not success unless grades explicitly measure success'}
