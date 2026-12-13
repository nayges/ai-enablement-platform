"""Pure, documented scoring functions (no DB): readiness, ROI, prioritisation, skills gap."""
from __future__ import annotations

from . import catalog
from .errors import AppError


def score_readiness(answers: dict[str, int]) -> dict:
    """Dimension score = mean answer / 4 * 100. Overall = weighted mean of dimensions. All questions required."""
    q = catalog.questionnaire()
    missing, dims = [], {}
    for d in q["dimensions"]:
        vals = []
        for item in d["questions"]:
            v = answers.get(item["key"])
            if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 4:
                missing.append(item["key"])
                continue
            vals.append(v)
        dims[d["key"]] = round(sum(vals) / (4 * len(d["questions"])) * 100, 1) if len(vals) == len(d["questions"]) else None
    if missing:
        raise AppError(422, "Every question needs an answer between 0 and 4", [{"detail": k} for k in missing])
    total_w = sum(d["weight"] for d in q["dimensions"])
    overall = round(sum(dims[d["key"]] * d["weight"] for d in q["dimensions"]) / total_w, 1)
    level = [lv["label"] for lv in q["levels"] if overall >= lv["min"]][-1]
    weakest = sorted(dims, key=lambda k: (dims[k], k))[:2]
    recs = [{"dimension": k, "score": dims[k], "action": q["recommendations"][k]} for k in weakest]
    return {"dimension_scores": dims, "overall": overall, "level": level, "recommendations": recs,
            "questionnaire_version": q["version"]}


def roi(annual_hours_saved: float, hourly_cost: float, implementation_cost: float, annual_run_cost: float) -> dict:
    benefit = annual_hours_saved * hourly_cost
    first_year_cost = implementation_cost + annual_run_cost
    net = benefit - first_year_cost
    roi_pct = round(net / first_year_cost * 100, 1) if first_year_cost > 0 else None
    monthly_gain = (benefit - annual_run_cost) / 12
    payback = round(implementation_cost / monthly_gain, 1) if monthly_gain > 0 else None
    return {"annual_benefit": round(benefit, 2), "first_year_cost": round(first_year_cost, 2),
            "first_year_net": round(net, 2), "roi_pct": roi_pct, "payback_months": payback}


def quadrant(impact: int, effort: int) -> str:
    if impact >= 3:
        return "quick_win" if effort <= 3 else "strategic_bet"
    return "fill_in" if effort <= 3 else "deprioritize"


def priority_score(impact: int, effort: int, roi_pct: float | None) -> float:
    """0-100. Value (impact 60% + capped ROI 40%) scaled by ease (effort 1 -> x1.0, effort 5 -> x0.6)."""
    roi_part = max(0.0, min(roi_pct or 0.0, 300.0)) / 300 * 40
    value = impact / 5 * 60 + roi_part
    ease = 0.5 + 0.5 * (6 - effort) / 5
    return round(value * ease, 1)


def skill_gap(job_role: str, levels: dict) -> dict[str, int]:
    targets = catalog.skills()["role_targets"].get(job_role, {})
    return {s: max(0, t - int(levels.get(s, 0))) for s, t in targets.items()}
