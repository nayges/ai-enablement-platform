import httpx
import pytest

from app.config import get_settings
from app.services import assistant

from .conftest import login


def uc_body(**kw):
    return {"title": "Contract clause finder", "description": "Find risky clauses in supplier contracts.",
            "impact": 4, "effort": 2, "risk_level": "high", "annual_hours_saved": 1200, "hourly_cost": 60,
            "implementation_cost": 20000, "annual_run_cost": 6000, **kw}


def test_dashboard_reflects_seeded_maturity(client):
    scores = {}
    for uid in ("maple-viewer", "corvid-viewer", "lumora-viewer"):
        d = client.get("/api/dashboard", headers=login(client, uid)).json()
        scores[uid] = d["readiness"]["overall"]
        assert len(d["adoption"]["weekly"]) == 12 and d["use_cases"]["total"] == 8
    assert scores["maple-viewer"] < scores["corvid-viewer"] < scores["lumora-viewer"]


def test_readiness_flow_roles(client):
    q = client.get("/api/readiness/questionnaire", headers=login(client, "maple-viewer")).json()
    answers = {x["key"]: 3 for d in q["dimensions"] for x in d["questions"]}
    v = login(client, "maple-viewer")
    assert client.post("/api/readiness/preview", json={"answers": answers}, headers=v).json()["overall"] == 75.0
    assert client.post("/api/readiness/assessments", json={"answers": answers}, headers=v).status_code == 403
    lead = login(client, "maple-lead")
    r = client.post("/api/readiness/assessments", json={"answers": answers, "notes": "Q4"}, headers=lead)
    assert r.status_code == 201 and r.json()["level"] == "Scaling"
    hist = client.get("/api/readiness/assessments", headers=lead).json()
    assert len(hist) == 3 and client.get("/api/readiness/latest", headers=lead).json()["id"] == r.json()["id"]
    bad = dict(answers)
    bad.pop("data_1")
    assert client.post("/api/readiness/preview", json={"answers": bad}, headers=v).status_code == 422


def test_use_case_lifecycle_with_guardrail_gates(client):
    c = login(client, "corvid-contributor")
    lead = login(client, "corvid-lead")
    teams = client.get("/api/teams", headers=c).json()
    r = client.post("/api/use-cases", json=uc_body(team_id=teams[0]["id"]), headers=c)
    assert r.status_code == 201
    uc = r.json()
    assert uc["quadrant"] == "quick_win" and uc["roi"]["annual_benefit"] == 72000
    assert uc["guardrails"]["total"] == 11  # high risk -> every checklist item applies
    assert client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "evaluating"}, headers=c).status_code == 403
    assert client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "production"}, headers=lead).status_code == 409
    client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "evaluating"}, headers=lead)
    blocked = client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "pilot"}, headers=lead)
    assert blocked.status_code == 409 and len(blocked.json()["issues"]) == 5
    items = {i["item_key"]: i["id"] for i in uc["guardrails"]["items"]}
    assert client.patch(f"/api/guardrail-checks/{items['au_approved_tool']}", json={"status": "met"}, headers=c).status_code == 403
    assert client.patch(f"/api/guardrail-checks/{items['ho_review_step']}", json={"status": "not_applicable"},
                        headers=lead).status_code == 422
    for i in uc["guardrails"]["items"]:
        if i["required_for"] == "pilot":
            assert client.patch(f"/api/guardrail-checks/{i['id']}", json={"status": "met", "note": "ok"}, headers=lead).status_code == 200
    ok = client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "pilot"}, headers=lead)
    assert ok.status_code == 200 and ok.json()["status"] == "pilot"
    assert client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "production"}, headers=lead).status_code == 409
    assert client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "rejected"}, headers=lead).status_code == 422
    rej = client.post(f"/api/use-cases/{uc['id']}/transition", json={"to": "rejected", "reason": "Vendor exit"}, headers=lead)
    assert rej.json()["status"] == "rejected"
    log = client.get("/api/audit", headers=lead).json()
    assert log[0]["action"] == "use_case.transition" and log[0]["detail"]["to_status"] == "rejected"
    assert client.get("/api/audit", headers=c).status_code == 403


def test_use_case_edit_rules_and_validation(client):
    c = login(client, "lumora-contributor")
    lead = login(client, "lumora-lead")
    uc = client.post("/api/use-cases", json=uc_body(risk_level="low"), headers=lead).json()
    assert uc["guardrails"]["total"] == 5
    assert client.patch(f"/api/use-cases/{uc['id']}", json={"impact": 2}, headers=c).status_code == 403
    r = client.patch(f"/api/use-cases/{uc['id']}", json={"risk_level": "medium", "effort": 5}, headers=lead).json()
    assert r["guardrails"]["total"] == 9 and r["quadrant"] == "strategic_bet"
    assert client.post("/api/use-cases", json=uc_body(impact=9), headers=c).status_code == 422
    assert client.post("/api/use-cases", json=uc_body(extra="x"), headers=c).status_code == 422
    assert client.post("/api/use-cases", json=uc_body(), headers=login(client, "lumora-viewer")).status_code == 403
    m = client.get("/api/use-cases/matrix", headers=c).json()
    scores = [i["priority_score"] for i in m["items"]]
    assert scores == sorted(scores, reverse=True) and m["total_annual_benefit"] > 0
    assert len(client.get("/api/use-cases?status=production", headers=c).json()) == 3
    assert client.get("/api/policies", headers=c).json()["policies"][0]["key"] == "acceptable_use"


def test_tenant_isolation(client):
    maple = login(client, "maple-admin")
    lumora_uc = client.get("/api/use-cases", headers=login(client, "lumora-admin")).json()[0]
    assert client.get(f"/api/use-cases/{lumora_uc['id']}", headers=maple).status_code == 404
    chk = lumora_uc["guardrails"]["items"][0]["id"]
    assert client.patch(f"/api/guardrail-checks/{chk}", json={"status": "met"}, headers=maple).status_code == 404
    assert client.patch("/api/guardrail-checks/999999", json={"status": "met"}, headers=maple).status_code == 404
    lumora_team = client.get("/api/teams", headers=login(client, "lumora-admin")).json()[0]["id"]
    assert client.post("/api/use-cases", json=uc_body(team_id=lumora_team), headers=maple).status_code == 404
    p = client.get("/api/prompts", headers=login(client, "lumora-admin")).json()[0]["id"]
    assert client.get(f"/api/prompts/{p}", headers=maple).status_code == 404


def test_training_heatmap_enrollment_and_skill_award(client):
    lead = login(client, "maple-lead")
    hm = client.get("/api/training/skills-gap", headers=lead).json()
    assert len(hm["rows"]) == 4 and hm["largest_gap"] in hm["org_average_gap"]
    emps = client.get("/api/training/employees", headers=lead).json()
    paths = client.get("/api/training/paths", headers=lead).json()
    found = {e["employee_id"] for e in client.get("/api/training/enrollments", headers=lead).json()}
    emp = next(e for e in emps if e["id"] not in found)
    path = next(p for p in paths if p["title"] == "AI Foundations")
    viewer = login(client, "maple-viewer")
    assert client.post("/api/training/enrollments", json={"employee_id": emp["id"], "path_id": path["id"]}, headers=viewer).status_code == 403
    en = client.post("/api/training/enrollments", json={"employee_id": emp["id"], "path_id": path["id"]}, headers=lead)
    assert en.status_code == 201
    assert client.post("/api/training/enrollments", json={"employee_id": emp["id"], "path_id": path["id"]}, headers=lead).status_code == 409
    eid = en.json()["id"]
    assert client.post(f"/api/training/enrollments/{eid}/complete-module", json={"module_key": "zzz"}, headers=lead).status_code == 422
    out = None
    for m in path["modules"]:
        out = client.post(f"/api/training/enrollments/{eid}/complete-module", json={"module_key": m["key"]}, headers=lead).json()
    assert out["status"] == "completed"
    for skill, lvl in path["skill_awards"].items():
        assert out["employee_skills"][skill] >= lvl
    again = client.post(f"/api/training/enrollments/{eid}/complete-module", json={"module_key": "intro"}, headers=lead)
    assert again.status_code == 409
    s = client.get("/api/training/summary", headers=lead).json()
    assert s["employees"] == 20 and s["completed"] >= 1


def test_create_learning_path_validation(client):
    lead = login(client, "corvid-lead")
    good = {"title": "Evaluation clinic", "modules": [{"key": "a", "title": "A", "minutes": 30}], "skill_awards": {"evaluation": 3}}
    r = client.post("/api/training/paths", json=good, headers=lead)
    assert r.status_code == 201 and r.json()["total_minutes"] == 30
    assert client.post("/api/training/paths", json={**good, "title": "x2", "skill_awards": {"juggling": 2}}, headers=lead).status_code == 422
    dup = {**good, "title": "x3", "modules": [{"key": "a", "title": "A", "minutes": 5}, {"key": "a", "title": "B", "minutes": 5}]}
    assert client.post("/api/training/paths", json=dup, headers=lead).status_code == 422
    assert client.post("/api/training/paths", json={**good, "title": "x4", "modules": [{"key": "a"}]}, headers=lead).status_code == 422
    assert client.post("/api/training/paths", json=good, headers=login(client, "corvid-contributor")).status_code == 403


def test_prompt_library_versioning_rating_render(client):
    c = login(client, "lumora-contributor")
    p = client.post("/api/prompts", json={"title": "Risk memo", "category": "governance",
                                          "body": "Write a risk memo about {{topic}} for {{audience}}."}, headers=c).json()
    assert p["variables"] == ["topic", "audience"] and p["current_version"] == 1
    assert client.post("/api/prompts", json={"title": "Risk memo", "category": "x1", "body": "dup body"}, headers=c).status_code == 409
    v2 = client.post(f"/api/prompts/{p['id']}/versions", json={"body": "Write a one-page risk memo on {{topic}}.",
                                                                "changelog": "Shorter"}, headers=c).json()
    assert v2["current_version"] == 2 and [v["version"] for v in v2["versions"]] == [2, 1]
    assert client.post(f"/api/prompts/{p['id']}/versions", json={"body": "Write a one-page risk memo on {{topic}}.",
                                                                  "changelog": "same"}, headers=c).status_code == 409
    other = login(client, "lumora-admin")
    seeded = next(x for x in client.get("/api/prompts", headers=c).json() if x["created_by"] != "lumora-contributor")
    assert client.post(f"/api/prompts/{seeded['id']}/versions", json={"body": "new body here", "changelog": "mine"},
                       headers=c).status_code == 403
    client.post(f"/api/prompts/{p['id']}/rate", json={"stars": 2}, headers=c)
    r = client.post(f"/api/prompts/{p['id']}/rate", json={"stars": 4, "comment": "better"}, headers=c).json()
    assert r["rating_count"] == 1 and r["rating_avg"] == 4
    r = client.post(f"/api/prompts/{p['id']}/rate", json={"stars": 5}, headers=other).json()
    assert r["rating_avg"] == 4.5
    assert client.post(f"/api/prompts/{p['id']}/rate", json={"stars": 6}, headers=other).status_code == 422
    ren = client.post(f"/api/prompts/{p['id']}/render", json={"values": {"topic": "vendor AI"}}, headers=c).json()
    assert ren == {"version": 2, "text": "Write a one-page risk memo on vendor AI."}
    miss = client.post(f"/api/prompts/{p['id']}/render", json={"values": {}, "version": 1}, headers=c)
    assert miss.status_code == 422 and len(miss.json()["issues"]) == 2
    assert client.post(f"/api/prompts/{p['id']}/render", json={"version": 9}, headers=c).status_code == 404
    assert len(client.get("/api/prompts?q=risk memo", headers=c).json()) == 1
    assert all(x["category"] == "data" for x in client.get("/api/prompts?category=data", headers=c).json())


def test_adoption_analytics_and_snapshots(client):
    lead = login(client, "corvid-lead")
    a = client.get("/api/analytics/adoption", headers=lead).json()
    assert len(a["weekly"]) == 12 and a["headcount"] == 145 and len(a["by_team"]) == 4
    assert [f["stage"] for f in a["funnel"]] == ["intake", "evaluating", "pilot", "production"]
    assert a["pilot_to_production_rate"] == 50.0
    team = client.get("/api/teams", headers=lead).json()[0]
    body = {"team_id": team["id"], "week_start": "2026-12-07", "active_users": 10, "sessions": 40, "minutes_saved": 600}
    assert client.post("/api/analytics/snapshots", json=body, headers=lead).status_code == 201
    body["active_users"] = 12
    assert client.post("/api/analytics/snapshots", json=body, headers=lead).json()["active_users"] == 12  # upsert
    a2 = client.get("/api/analytics/adoption", headers=lead).json()
    assert a2["weekly"][-1]["week_start"] == "2026-12-07" and a2["weekly"][-1]["active_users"] == 12
    assert client.post("/api/analytics/snapshots", json={**body, "week_start": "2026-12-08"}, headers=lead).status_code == 422
    assert client.post("/api/analytics/snapshots", json={**body, "active_users": 10_000}, headers=lead).status_code == 422
    assert client.post("/api/analytics/snapshots", json=body, headers=login(client, "corvid-contributor")).status_code == 403
    assert len(client.get("/api/analytics/adoption?weeks=4", headers=lead).json()["weekly"]) == 4


@pytest.mark.parametrize("question,expect", [
    ("How is our readiness?", "Scaling"), ("Which use case should we prioritize?", "Top priorities"),
    ("Where is our biggest skill gap?", "skill gap"), ("Best prompt template?", "highest-rated"),
    ("Any guardrail risk?", "guardrail items"), ("hello", "I can help")])
def test_mock_assistant_is_deterministic_and_grounded(client, question, expect):
    h = login(client, "lumora-contributor")
    a = client.post("/api/assistant/chat", json={"message": question}, headers=h).json()
    b = client.post("/api/assistant/chat", json={"message": question}, headers=h).json()
    assert a == b and a["provider"] == "mock" and expect in a["answer"]


def test_assistant_input_limits(client):
    h = login(client, "maple-viewer")
    assert client.post("/api/assistant/chat", json={"message": "   "}, headers=h).status_code == 422
    assert client.post("/api/assistant/chat", json={"message": "x" * 2500}, headers=h).status_code == 422


def test_openai_compatible_provider_and_fallback(client, session, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai_compatible")
    get_settings.cache_clear()
    s = get_settings()
    from app.services.errors import AppError
    with pytest.raises(AppError):
        assistant.ask(session, s, "maple-crest", "hi")
    monkeypatch.setenv("AI_API_KEY", "sk-test-not-real")
    get_settings.cache_clear()
    s = get_settings()
    seen = {}

    def ok(req: httpx.Request):
        seen["url"], seen["auth"], seen["body"] = str(req.url), req.headers["authorization"], req.read().decode()
        return httpx.Response(200, json={"choices": [{"message": {"content": " Real answer "}}]})

    out = assistant.ask(session, s, "maple-crest", "readiness?", transport=httpx.MockTransport(ok))
    assert out == {"answer": "Real answer", "provider": "openai_compatible", "fallback": False}
    assert seen["url"].endswith("/chat/completions") and seen["auth"] == "Bearer sk-test-not-real"
    from app.models import Employee
    names = [e.name for e in session.query(Employee).filter_by(org_id="maple-crest")]
    assert "Maple Crest" in seen["body"] and not any(n in seen["body"] for n in names)  # aggregates only
    down = assistant.ask(session, s, "maple-crest", "readiness?", transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    assert down["fallback"] is True and down["provider"] == "mock"
    get_settings.cache_clear()


def test_empty_org_assistant_answers(client, session):
    from app.models import Organization
    session.add(Organization(id="empty-co", name="Empty Co", industry="Test", employees=1))
    session.commit()
    s = get_settings()
    for q in ("readiness", "use case", "skill", "prompt"):
        assert assistant.ask(session, s, "empty-co", q)["answer"]
