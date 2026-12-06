import smtplib
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from app.core.migrate import ensure_columns
from app.main import app
from app.services import mail

PROFILE = {
    "name": "Test Student", "email": "Test.Student@Example.com", "college": "KLE Technological University",
    "education": [{"institution": "KLE Technological University", "degree": "B.E. Computer Science (AI)", "period": "2023 - 2027"}],
    "skills": ["Python", "FastAPI", "PostgreSQL", "Kafka", "Docker"],
    "experience": [{"title": "Backend Developer Intern | Acme Data", "details": "Built ETL pipelines"}],
    "projects": [{"title": "Voice notes app", "details": "Speech recognition with a transformer language model"}],
    "interests": [], "career_goals": "Backend internship at a data-focused startup",
    "preferred_domains": ["AI/ML"], "preferred_locations": ["Bengaluru"],
}
OWN = "test.student@example.com"


@pytest.fixture(autouse=True)
def profile(client):
    assert client.put("/api/profile", json=PROFILE).status_code == 200


def fid(client, name):
    return client.get("/api/founders", params={"q": name}).json()["items"][0]["id"]


def gen(client, name, variant=0):
    r = client.post("/api/email/generate", json={"founder_id": fid(client, name), "variant": variant})
    assert r.status_code == 200, r.text
    return r.json()


def make_draft(client, name="Vivek Raghavan", **over):
    g = gen(client, name)
    payload = {"founder_id": fid(client, name), "subject": g["subject"], "body": g["body"], "facts_used": g["facts_used"], **over}
    r = client.post("/api/email/drafts", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


# ---------- generation ----------
def test_generated_email_uses_real_facts_and_stays_in_length(client):
    g = gen(client, "Vivek Raghavan")
    body = g["body"]
    assert 100 <= g["word_count"] <= 160 and g["word_count"] == len(body.split())
    assert body.startswith("Hi Vivek,") and "Test Student" in body and "Sarvam AI" in body
    assert "Voice notes app" in body and "KLE Technological University" in body
    assert "Backend Developer Intern" in body and "Acme Data" in body
    assert "Backend internship at a data-focused startup" in body and "internship" in body
    kinds = {f["kind"] for f in g["facts_used"]}
    assert {"startup_description", "user_project", "user_education", "user_goal"} <= kinds
    desc = next(f for f in g["facts_used"] if f["kind"] == "startup_description")
    assert desc["sources"] and desc["sources"][0]["url"].startswith("https://")
    for invented in ("Rust", "Kubernetes", "TensorFlow", "I have used", "mutual", "we met"):
        assert invented not in body
    assert g["founder_verified"] is True


def test_unverified_founder_gets_no_startup_or_founder_claims(client):
    g = gen(client, "Nithin Kamath")
    assert g["founder_verified"] is False and g["warnings"]
    assert "Stock broking" not in g["body"] and "Zerodha" in g["body"]
    assert not {"startup_description", "founder_background"} & {f["kind"] for f in g["facts_used"]}
    assert any("source-verified" in w for w in g["warnings"])


def test_regenerate_is_deterministic_and_varies(client):
    a0, a0b, a1 = gen(client, "Harshil Mathur", 0), gen(client, "Harshil Mathur", 0), gen(client, "Harshil Mathur", 1)
    assert a0 == a0b and (a0["subject"], a0["body"]) != (a1["subject"], a1["body"])


def test_generation_needs_a_name_and_a_real_founder(client):
    client.put("/api/profile", json={**PROFILE, "name": ""})
    r = client.post("/api/email/generate", json={"founder_id": fid(client, "Vivek"), "variant": 0})
    assert r.status_code == 422 and "name" in r.json()["detail"].lower()
    assert client.post("/api/email/generate", json={"founder_id": 99999}).status_code == 404


def test_sparse_profile_is_neutral_not_invented(client):
    client.put("/api/profile", json={"name": "Sparse User", "email": "s@example.com"})
    g = gen(client, "Ankit Sobti")
    assert "Sparse User" in g["body"] and "built" not in g["body"].lower() and "I've also worked" not in g["body"]
    assert g["warnings"]


# ---------- drafts ----------
def test_draft_crud_persists_and_recipient_is_locked_to_own_address(client):
    d = make_draft(client)
    assert d["recipient"].lower() == OWN and d["status"] == "draft" and d["outreach_id"]
    assert client.put(f"/api/email/drafts/{d['id']}", json={"recipient": "founder@sarvam.ai"}).status_code == 422
    assert client.post("/api/email/drafts", json={"founder_id": d["founder_id"], "subject": "x", "body": "y", "recipient": "someone@else.com"}).status_code == 422
    r = client.put(f"/api/email/drafts/{d['id']}", json={"subject": "My edited subject", "body": "Edited body text"})
    assert r.status_code == 200 and r.json()["subject"] == "My edited subject"
    with TestClient(app) as fresh:  # reload
        got = fresh.get(f"/api/email/drafts/{d['id']}").json()
        assert got["subject"] == "My edited subject" and got["body"] == "Edited body text"
        assert d["id"] in [x["id"] for x in fresh.get("/api/email/drafts").json()]
    assert client.put(f"/api/email/drafts/{d['id']}", json={"subject": "bad\nsubject"}).status_code == 422
    assert client.put(f"/api/email/drafts/{d['id']}", json={"body": ""}).status_code == 422
    assert client.get("/api/email/drafts/99999").status_code == 404


# ---------- test sending: safety rules ----------
def test_test_send_rejects_any_other_recipient_on_the_backend(client):
    d = make_draft(client)
    for bad in ("founder@sarvam.ai", "someone@else.com", "not-an-email", ""):
        r = client.post("/api/email/test-send", json={"draft_id": d["id"], "recipient": bad, "confirm": True})
        assert r.status_code == 403, bad
    assert client.get(f"/api/email/drafts/{d['id']}").json()["test_send_status"] == "none"
    r = client.post("/api/email/test-send", json={"draft_id": d["id"], "recipient": OWN, "confirm": False})
    assert r.status_code == 403  # explicit confirmation required


def test_test_send_without_profile_email_is_rejected(client):
    d = make_draft(client)
    client.put("/api/profile", json={**PROFILE, "email": ""})
    r = client.post("/api/email/test-send", json={"draft_id": d["id"], "recipient": "anyone@example.com", "confirm": True})
    assert r.status_code == 403


def test_without_smtp_the_send_is_simulated_and_labelled(client):
    assert client.get("/api/email/status").json()["mode"] == "simulated"
    d = make_draft(client)
    r = client.post("/api/email/test-send", json={"draft_id": d["id"], "recipient": "TEST.STUDENT@example.com", "confirm": True})
    assert r.status_code == 200
    j = r.json()
    assert j["mode"] == "simulated" and "No email was sent" in j["message"]
    assert j["draft"]["test_send_status"] == "simulated" and j["draft"]["status"] == "test_sent" and j["draft"]["test_sent_at"]
    out = client.get(f"/api/outreach/{d['outreach_id']}").json()
    assert out["test_send_status"] == "simulated" and out["status"] == "test_sent"
    assert any("simulated" in e["text"].lower() for e in out["events"])


class FakeSMTP:
    sent = []
    fail = False

    def __init__(self, host, port, timeout=None):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, u, p):
        pass

    def send_message(self, msg, to_addrs=None):
        if FakeSMTP.fail:
            raise smtplib.SMTPException("boom: secret-password")
        FakeSMTP.sent.append((msg, to_addrs))


class Cfg:
    smtp_host, smtp_port, smtp_user, smtp_password, smtp_from = "smtp.example.test", 587, "u", "secret-password", "app@example.test"


def test_real_smtp_path_sends_only_to_own_address_and_failures_are_not_reported_as_sent(client, monkeypatch):
    monkeypatch.setattr(mail, "get_settings", lambda: Cfg)
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    FakeSMTP.sent, FakeSMTP.fail = [], False
    assert client.get("/api/email/status").json()["mode"] == "smtp"
    d = make_draft(client)
    r = client.post("/api/email/test-send", json={"draft_id": d["id"], "recipient": OWN, "confirm": True}).json()
    assert r["mode"] == "sent" and r["draft"]["test_send_status"] == "sent"
    (msg, to), = FakeSMTP.sent
    assert to == [OWN] and msg["To"] == OWN and msg["Subject"].startswith("[StartupConnect TEST]")
    assert "No founder received this email" in msg.get_content()
    d2 = make_draft(client, "Pratyush Kumar")
    FakeSMTP.fail = True
    f = client.post("/api/email/test-send", json={"draft_id": d2["id"], "recipient": OWN, "confirm": True}).json()
    assert f["mode"] == "failed" and f["draft"]["test_send_status"] == "failed" and f["draft"]["status"] == "draft"
    assert "secret-password" not in str(f) and "boom" not in str(f)


# ---------- outreach tracker ----------
def test_outreach_workflow_status_notes_followups_reply_delete(client):
    d = make_draft(client, "Ritesh Arora" if False else "Ganesh Gopalan")
    oid = d["outreach_id"]
    today = date.today()
    s = client.post(f"/api/outreach/{oid}/status", json={"status": "ready_for_review"}).json()
    assert s["status"] == "ready_for_review"
    assert client.post(f"/api/outreach/{oid}/status", json={"status": "bogus"}).status_code == 422
    n = client.put(f"/api/outreach/{oid}", json={"notes": "Call after the demo day"}).json()
    assert n["notes"] == "Call after the demo day"
    for when, state in ((today - timedelta(days=2), "overdue"), (today, "due_today"), (today + timedelta(days=3), "upcoming")):
        j = client.post(f"/api/outreach/{oid}/follow-up", json={"date": when.isoformat()}).json()
        assert j["follow_up_state"] == state and j["next_follow_up"] == when.isoformat()
    assert client.post(f"/api/outreach/{oid}/follow-up", json={"date": (today + timedelta(days=900)).isoformat()}).status_code == 422
    client.post(f"/api/outreach/{oid}/follow-up", json={"date": (today - timedelta(days=1)).isoformat()})
    sm = client.get("/api/outreach/summary").json()
    assert [x["outreach_id"] for x in sm["overdue"]] == [oid] and sm["follow_up_due"] >= 1
    assert client.get("/api/overview").json()["upcoming_follow_ups"][0]["outreach_id"] == oid
    done = client.post(f"/api/outreach/{oid}/follow-up/complete").json()
    assert done["next_follow_up"] is None and done["follow_up_state"] == "none"
    assert client.post(f"/api/outreach/{oid}/follow-up/complete").status_code == 409
    assert client.get("/api/outreach/summary").json()["overdue"] == []
    client.post(f"/api/outreach/{oid}/follow-up", json={"date": (today + timedelta(days=5)).isoformat()})
    r = client.post(f"/api/outreach/{oid}/status", json={"status": "replied"}).json()
    assert r["status"] == "replied" and r["reply_recorded_at"] and r["next_follow_up"] is None
    kinds = [e["kind"] for e in r["events"]]
    assert "reply" in kinds and "follow_up" in kinds and "notes" in kinds
    assert client.delete(f"/api/outreach/{oid}").status_code == 400  # needs confirmation
    assert client.delete(f"/api/outreach/{oid}", params={"confirm": True}).status_code == 204
    assert client.get(f"/api/outreach/{oid}").status_code == 404 and client.get(f"/api/email/drafts/{d['id']}").status_code == 404
    assert any("Deleted" in a["text"] for a in client.get("/api/overview").json()["recent_activity"])


def test_filters_sorting_summary_and_overview_match_the_database(client):
    for rec in client.get("/api/outreach").json()["items"]:
        client.delete(f"/api/outreach/{rec['id']}", params={"confirm": True})
    a = make_draft(client, "Vivek Raghavan")
    b = make_draft(client, "Harshil Mathur")
    c = make_draft(client, "Abhinav Asthana")
    client.post(f"/api/outreach/{b['outreach_id']}/status", json={"status": "closed"})
    client.post(f"/api/outreach/{c['outreach_id']}/status", json={"status": "replied"})
    client.post(f"/api/outreach/{a['outreach_id']}/follow-up", json={"date": (date.today() + timedelta(days=2)).isoformat()})
    client.post("/api/email/test-send", json={"draft_id": a["id"], "recipient": OWN, "confirm": True})
    sm = client.get("/api/outreach/summary").json()
    assert (sm["total"], sm["closed"], sm["replied"], sm["test_sent"], sm["test_emails_simulated"], sm["test_emails_sent"]) == (3, 1, 1, 1, 1, 0)
    ov = client.get("/api/overview").json()
    assert ov["emails_drafted"] == 3 and ov["replies_recorded"] == 1 and ov["test_emails_sent"] == 1 and ov["test_emails_simulated"] == 1
    assert {s["status"]: s["count"] for s in ov["outreach_by_status"]} == {"draft": 0, "ready_for_review": 0, "test_sent": 1, "follow_up_due": 0, "replied": 1, "closed": 1}
    assert ov["recent_activity"] and ov["upcoming_follow_ups"][0]["outreach_id"] == a["outreach_id"]
    assert [i["founder_name"] for i in client.get("/api/outreach", params={"status": "closed"}).json()["items"]] == ["Harshil Mathur"]
    assert [i["founder_name"] for i in client.get("/api/outreach", params={"founder": "asthana"}).json()["items"]] == ["Abhinav Asthana"]
    assert client.get("/api/outreach", params={"domain": "AI/ML"}).json()["total"] == 1
    assert client.get("/api/outreach", params={"created_from": (date.today() + timedelta(days=1)).isoformat()}).json()["total"] == 0
    assert client.get("/api/outreach", params={"sort": "follow_up"}).json()["items"][0]["id"] == a["outreach_id"]
    assert client.get("/api/outreach", params={"sort": "oldest"}).json()["items"][0]["id"] == a["outreach_id"]
    assert client.get("/api/outreach", params={"sort": "updated"}).json()["items"][0]["id"] in {a["outreach_id"], c["outreach_id"]}
    with TestClient(app) as fresh:
        assert fresh.get("/api/outreach/summary").json() == sm


def test_migration_adds_phase4_columns_to_an_old_database(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path}/old.db")
    with eng.begin() as c:
        c.execute(text("CREATE TABLE email_drafts (id INTEGER PRIMARY KEY, subject TEXT)"))
        c.execute(text("CREATE TABLE outreach_records (id INTEGER PRIMARY KEY, status TEXT)"))
    ensure_columns(eng)
    ensure_columns(eng)  # idempotent
    cols = {c["name"] for c in inspect(eng).get_columns("email_drafts")}
    assert {"recipient", "test_send_status", "test_sent_at", "test_send_note"} <= cols
    assert {"created_at", "reply_recorded_at"} <= {c["name"] for c in inspect(eng).get_columns("outreach_records")}
