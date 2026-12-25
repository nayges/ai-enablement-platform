import csv
import io
import json

from .conftest import login

BRIEF_KEYS = {"organization", "generated_at", "window_weeks", "readiness", "portfolio", "skills", "adoption",
              "recommended_actions"}


def brief(client, user, query=""):
    r = client.get(f"/api/analytics/executive-brief{query}", headers=login(client, user))
    assert r.status_code == 200, r.text
    return r.json()


def test_brief_structure_and_values_for_demo_orgs(client):
    maple = brief(client, "maple-viewer")
    lumora = brief(client, "lumora-lead")
    for b in (maple, lumora):
        assert set(b) == BRIEF_KEYS
        assert b["window_weeks"] == 12
        assert b["generated_at"].endswith("+00:00")
        assert set(b["portfolio"]) == {"total", "by_status", "total_annual_benefit", "blocked_for_pilot", "top_priorities"}
        assert set(b["portfolio"]["by_status"]) == {"intake", "evaluating", "pilot", "production", "rejected"}
        assert sum(b["portfolio"]["by_status"].values()) == b["portfolio"]["total"] == 8
        assert len(b["portfolio"]["top_priorities"]) == 5
        scores = [t["priority_score"] for t in b["portfolio"]["top_priorities"]]
        assert scores == sorted(scores, reverse=True)
        assert set(b["portfolio"]["top_priorities"][0]) == {"id", "title", "status", "risk_level", "quadrant",
                                                            "priority_score", "annual_benefit", "roi_pct", "open_blockers"}
        gaps = [t["average_gap"] for t in b["skills"]["teams_by_gap"]]
        assert gaps == sorted(gaps, reverse=True)
        assert b["recommended_actions"] and all(a["priority"] in ("high", "medium") for a in b["recommended_actions"])
        prios = [a["priority"] for a in b["recommended_actions"]]
        assert prios == sorted(prios, key=lambda p: p != "high")
        dash = client.get("/api/dashboard", headers=login(client, "maple-viewer" if b is maple else "lumora-lead")).json()
        assert b["portfolio"]["total_annual_benefit"] == dash["use_cases"]["total_annual_benefit"]
        assert b["adoption"]["active_users_latest"] == dash["adoption"]["active_users_latest"]
        assert b["readiness"]["overall"] == dash["readiness"]["overall"]

    assert maple["organization"] == {"id": "maple-crest", "name": "Maple Crest Health Network",
                                     "industry": "Healthcare", "employees": 1800}
    assert lumora["organization"]["id"] == "lumora-financial"
    assert maple["readiness"]["overall"] < lumora["readiness"]["overall"]
    assert [w["dimension"] for w in maple["readiness"]["weakest_dimensions"]] == ["governance", "data"]
    assert len(maple["readiness"]["weakest_dimensions"]) == 2
    assert len(maple["portfolio"]["blocked_for_pilot"]) > len(lumora["portfolio"]["blocked_for_pilot"])
    for b in maple["portfolio"]["blocked_for_pilot"]:
        assert b["status"] in ("intake", "evaluating") and b["blocker_count"] >= 1 and b["gates"]
    assert maple["adoption"]["latest_adoption_rate"] < lumora["adoption"]["latest_adoption_rate"]
    assert any(a["area"] == "adoption" for a in maple["recommended_actions"])
    assert maple["skills"]["largest_gap"] in maple["skills"]["org_average_gap"]
    assert set(maple["skills"]["training"]) == {"employees", "enrollments", "completed", "completion_rate"}
    # deterministic apart from the generation timestamp
    again = brief(client, "maple-viewer")
    assert {k: v for k, v in again.items() if k != "generated_at"} == {k: v for k, v in maple.items() if k != "generated_at"}


def test_brief_is_scoped_to_the_callers_org_and_clamps_weeks(client):
    assert client.get("/api/analytics/executive-brief").status_code == 401
    maple = brief(client, "maple-admin")
    lumora = brief(client, "lumora-admin")
    maple_ids = {t["id"] for t in maple["portfolio"]["top_priorities"]} | {b["id"] for b in maple["portfolio"]["blocked_for_pilot"]}
    lumora_ids = {t["id"] for t in lumora["portfolio"]["top_priorities"]} | {b["id"] for b in lumora["portfolio"]["blocked_for_pilot"]}
    assert maple_ids and lumora_ids and not (maple_ids & lumora_ids)
    titles = {u["title"] for u in client.get("/api/use-cases", headers=login(client, "lumora-admin")).json()}
    assert all(b["title"] in titles for b in lumora["portfolio"]["blocked_for_pilot"])
    assert brief(client, "maple-admin", "?weeks=0")["window_weeks"] == 1
    assert brief(client, "maple-admin", "?weeks=500")["window_weeks"] == 52
    assert brief(client, "maple-admin", "?weeks=4")["window_weeks"] == 4
    assert client.get("/api/analytics/executive-brief?weeks=abc", headers=login(client, "maple-admin")).status_code == 422
    hours4 = brief(client, "maple-admin", "?weeks=4")["adoption"]["total_hours_saved"]
    assert hours4 <= maple["adoption"]["total_hours_saved"]


def test_export_json_and_csv(client, session):
    from app.models import AuditEvent
    h = login(client, "corvid-lead")
    j = client.get("/api/analytics/executive-brief/export?format=json&weeks=8", headers=h)
    assert j.status_code == 200
    assert j.headers["content-type"].startswith("application/json")
    assert j.headers["content-disposition"] == 'attachment; filename="enablement-brief-corvid-freight.json"'
    assert j.headers["x-content-type-options"] == "nosniff"
    data = json.loads(j.text)
    assert data["organization"]["id"] == "corvid-freight" and data["window_weeks"] == 8

    c = client.get("/api/analytics/executive-brief/export?format=csv", headers=h)
    assert c.status_code == 200
    assert c.headers["content-type"].startswith("text/csv")
    assert c.headers["content-disposition"] == 'attachment; filename="enablement-brief-corvid-freight.csv"'
    assert c.headers["x-content-type-options"] == "nosniff"
    rows = list(csv.reader(io.StringIO(c.text)))
    assert rows[0] == ["section", "item", "metric", "value", "detail"]
    assert all(len(r) == 5 for r in rows)
    sections = {r[0] for r in rows[1:]}
    assert {"organization", "readiness", "portfolio", "top_priorities", "skills", "adoption",
            "recommended_actions"} <= sections
    assert any(r[0] == "organization" and r[3] == "Corvid Freight Logistics" for r in rows)

    default = client.get("/api/analytics/executive-brief/export", headers=h)
    assert default.status_code == 200 and json.loads(default.text)["organization"]["id"] == "corvid-freight"

    session.expire_all()
    events = session.query(AuditEvent).filter_by(action="analytics.brief_exported").order_by(AuditEvent.id).all()
    assert len(events) == 3
    assert events[0].entity_type == "analytics" and events[0].entity_id == "corvid-freight"
    assert events[0].detail == {"format": "json", "weeks": 8}
    assert events[1].detail == {"format": "csv", "weeks": 12}
    assert all(e.org_id == "corvid-freight" for e in events)
    # viewers may export too (read-only roles)
    assert client.get("/api/analytics/executive-brief/export?format=csv",
                      headers=login(client, "maple-viewer")).status_code == 200


def test_export_rejects_invalid_format(client, session):
    from app.models import AuditEvent
    h = login(client, "maple-admin")
    for bad in ("xml", "pdf", "JSON", ""):
        r = client.get(f"/api/analytics/executive-brief/export?format={bad}", headers=h)
        assert r.status_code == 422, bad
    assert client.get("/api/analytics/executive-brief/export?format=csv").status_code == 401
    assert session.query(AuditEvent).filter_by(action="analytics.brief_exported").count() == 0


def test_csv_neutralizes_formula_injection(client):
    from app.services.enablement import csv_safe, executive_brief_csv
    for bad in ("=CMD()", "+1", "-2+3", "@SUM(A1)", "\tx", "\rx"):
        assert csv_safe(bad) == "'" + bad
    assert csv_safe("Normal title") == "Normal title" and csv_safe(None) == "" and csv_safe(-3) == "'-3"

    h = login(client, "maple-contributor")
    body = {"title": "=CMD(\"calc\")", "description": "Formula-like title.", "impact": 5, "effort": 1,
            "risk_level": "low", "annual_hours_saved": 5000, "hourly_cost": 90, "implementation_cost": 1000,
            "annual_run_cost": 500}
    created = client.post("/api/use-cases", json=body, headers=h)
    assert created.status_code == 201, created.text
    b = brief(client, "maple-contributor")
    assert any(t["title"] == '=CMD("calc")' for t in b["portfolio"]["top_priorities"])
    text = client.get("/api/analytics/executive-brief/export?format=csv", headers=h).text
    rows = list(csv.reader(io.StringIO(text)))
    items = [r[1] for r in rows]
    assert "'=CMD(\"calc\")" in items
    assert not any(cell.startswith(("=", "+", "@")) for r in rows for cell in r)
    assert executive_brief_csv(b).startswith("section,item,metric,value,detail")


def test_sparse_org_brief(client, session):
    from app.models import Organization, User
    session.add(Organization(id="empty-co", name="Empty Co", industry="Test", employees=5))
    session.flush()
    session.add(User(id="empty-admin", org_id="empty-co", email="a@empty.example", name="Empty Admin", role="admin"))
    session.commit()
    b = brief(client, "empty-admin")
    assert b["readiness"] is None
    assert b["portfolio"]["total"] == 0 and b["portfolio"]["blocked_for_pilot"] == [] and b["portfolio"]["top_priorities"] == []
    assert b["portfolio"]["total_annual_benefit"] == 0
    assert b["skills"]["teams_by_gap"] == [] and b["skills"]["training"]["employees"] == 0
    assert b["adoption"]["active_users_latest"] == 0 and b["adoption"]["latest_adoption_rate"] == 0.0
    assert b["adoption"]["pilot_to_production_rate"] is None and b["adoption"]["active_users_change"] is None
    areas = [a["area"] for a in b["recommended_actions"]]
    assert areas[0] == "readiness" and "portfolio" in areas
    assert b["recommended_actions"][0]["priority"] == "high"
    rows = list(csv.reader(io.StringIO(client.get("/api/analytics/executive-brief/export?format=csv",
                                                  headers=login(client, "empty-admin")).text)))
    assert ["readiness", "", "overall", "", "No assessment yet"] in rows
    j = client.get("/api/analytics/executive-brief/export?format=json", headers=login(client, "empty-admin"))
    assert j.status_code == 200 and json.loads(j.text)["readiness"] is None


def test_recommended_actions_fallback_and_medium_branches():
    from app.services.enablement import csv_safe, recommended_actions
    readiness = {"weakest_dimensions": [{"dimension": "culture", "score": 70.0}, {"dimension": "custom", "score": 75.0}]}
    portfolio = {"total": 3, "by_status": {"intake": 0, "evaluating": 0, "pilot": 1, "production": 2}, "blocked_for_pilot": []}
    skills = {"largest_gap": "prompting", "org_average_gap": {"prompting": 0.0}, "teams_by_gap": []}
    adoption = {"headcount": 10, "latest_adoption_rate": 80.0}
    out = recommended_actions({**readiness, "weakest_dimensions": []}, portfolio, skills, adoption)
    assert out == [{"priority": "medium", "area": "program",
                    "action": "Keep the current cadence: review readiness, guardrails and adoption monthly with sponsors."}]
    adoption = {"headcount": 10, "latest_adoption_rate": 30.0}
    out = recommended_actions(readiness, portfolio, skills, adoption)
    assert [a["priority"] for a in out[:2]] == ["medium", "medium"]
    assert any(a["area"] == "adoption" and a["priority"] == "medium" for a in out)
    assert any("targeted improvements" in a["action"] for a in out)
    assert csv_safe(["=a", "b"]) == "'=a; b" and csv_safe({"k": "@x"}) == "k: '@x"
