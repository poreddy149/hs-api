from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_case_runs_all_steps():
    r = client.post("/api/cases/1000123/run")
    assert r.status_code == 200
    body = r.json()
    assert body["result"] == "done"
    assert body["case_id"] == "1000123"


def test_case_fails_at_step():
    r = client.post("/api/cases/9000001/run", params={"fail_at": "run_rules"})
    assert r.status_code == 500
    assert "run_rules" in r.json()["detail"]