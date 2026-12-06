from fastapi.testclient import TestClient

from app.main import app


def test_overview_empty_db_returns_zeros_and_no_fake_data():
    with TestClient(app) as c:
        r = c.get("/api/overview")
        assert r.status_code == 200
        body = r.json()
        assert body["saved_founders"] == 0
        assert body["emails_drafted"] == 0
        assert body["profile_complete"] is False
        assert [s["status"] for s in body["outreach_by_status"]][0] == "draft"
        assert body["recent_activity"] == []
