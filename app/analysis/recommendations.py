from __future__ import annotations


def build_recommendations(change_types: list[str], roas_delta_pct: float, spend_delta_pct: float) -> list[str]:
    recs: list[str] = []
    lowered = {c.lower() for c in change_types}

    if roas_delta_pct < -10:
        recs.append("Rollback the highest-risk change set from the grouped window.")
        recs.append("Isolate these edits in a duplicate campaign to validate causal lift before full rollout.")

    if "keyword_add" in lowered or "match_type_edit" in lowered:
        recs.append("Tighten match types and expand negative keywords for query control.")

    if spend_delta_pct > 15 and roas_delta_pct < 0:
        recs.append("Set budget guardrails and pacing alerts until efficiency stabilizes.")

    if not recs:
        recs.append("No urgent rollback needed; continue monitoring for two additional windows.")

    return recs
