"""Global line assignment proposals requiring human confirmation."""

import numpy as np
from rapidfuzz.fuzz import token_sort_ratio
from scipy.optimize import linear_sum_assignment


def propose_lines(order_lines, other_lines):
    if not order_lines or not other_lines or max(len(order_lines), len(other_lines)) > 200:
        return []
    scores = np.array(
        [
            [token_sort_ratio(a["description"], b["description"]) for b in other_lines]
            for a in order_lines
        ]
    )
    ordered, other = linear_sum_assignment(100 - scores)
    proposals = []
    for i, j in zip(ordered, other, strict=True):
        score = float(scores[i, j])
        alternatives = sorted(scores[:, j], reverse=True)
        margin = score - float(alternatives[1]) if len(alternatives) > 1 else score
        if score >= 75:
            proposals.append(
                {
                    "order_line": int(i),
                    "other_line": int(j),
                    "score": score,
                    "margin": margin,
                    "requires_human_review": True,
                    "algorithm": "global_bipartite_description_assignment",
                }
            )
    return proposals
