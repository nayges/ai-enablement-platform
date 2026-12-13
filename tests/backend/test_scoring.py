import pytest

from app.services import scoring
from app.services.errors import AppError


def all_answers(v):
    from app.services import catalog
    return {q["key"]: v for d in catalog.questionnaire()["dimensions"] for q in d["questions"]}


def test_readiness_extremes_and_levels():
    assert scoring.score_readiness(all_answers(0))["overall"] == 0
    top = scoring.score_readiness(all_answers(4))
    assert top["overall"] == 100 and top["level"] == "Transforming"
    assert scoring.score_readiness(all_answers(2))["level"] == "Experimenting"  # exactly 50
    assert scoring.score_readiness(all_answers(3))["level"] == "Scaling"  # 75


def test_readiness_weakest_dimensions_drive_recommendations():
    a = all_answers(4)
    for k in ("governance_1", "governance_2", "data_1"):
        a[k] = 0
    r = scoring.score_readiness(a)
    assert r["dimension_scores"]["governance"] == 50.0 and r["dimension_scores"]["data"] == 75.0
    assert [x["dimension"] for x in r["recommendations"]] == ["governance", "data"]


@pytest.mark.parametrize("bad", [5, -1, "3", True, None])
def test_readiness_rejects_invalid_answers(bad):
    a = all_answers(2)
    a["skills_1"] = bad
    with pytest.raises(AppError) as e:
        scoring.score_readiness(a)
    assert e.value.status == 422 and e.value.issues == [{"detail": "skills_1"}]


def test_roi_math():
    r = scoring.roi(1000, 50, 20000, 10000)
    assert r == {"annual_benefit": 50000, "first_year_cost": 30000, "first_year_net": 20000, "roi_pct": 66.7,
                 "payback_months": 6.0}


def test_roi_edge_cases():
    assert scoring.roi(0, 0, 0, 0)["roi_pct"] is None
    assert scoring.roi(10, 10, 1000, 500)["payback_months"] is None  # never pays back


@pytest.mark.parametrize("impact,effort,q", [(5, 1, "quick_win"), (3, 3, "quick_win"), (4, 4, "strategic_bet"),
                                             (2, 2, "fill_in"), (1, 5, "deprioritize")])
def test_quadrants(impact, effort, q):
    assert scoring.quadrant(impact, effort) == q


def test_priority_score_monotonic():
    assert scoring.priority_score(5, 1, 300) == 100.0
    assert scoring.priority_score(5, 1, 100) > scoring.priority_score(5, 3, 100) > scoring.priority_score(5, 5, 100)
    assert scoring.priority_score(1, 5, None) == pytest.approx(7.2)
    assert scoring.priority_score(3, 2, 9999) == scoring.priority_score(3, 2, 300)  # ROI capped


def test_skill_gap_uses_role_targets():
    assert scoring.skill_gap("Engineer", {"automation": 1, "prompting": 5})["automation"] == 3
    assert scoring.skill_gap("Engineer", {"prompting": 5})["prompting"] == 0
    assert scoring.skill_gap("Unknown", {}) == {}
