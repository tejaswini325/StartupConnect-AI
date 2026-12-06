from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import seed
from app.core.database import SessionLocal
from app.main import app
from app.models import Founder, FounderSource, Startup
from app.services import matching

EMPTY = dict(name="", email="", college="", education=[], skills=[], experience=[], projects=[], interests=[],
             career_goals="", preferred_domains=[], preferred_locations=[])
FULL = {**EMPTY, "name": "Test User", "college": "KLE Technological University", "skills": ["Python", "FastAPI", "PostgreSQL", "Kafka", "Docker"],
        "education": [{"institution": "KLE Technological University", "degree": "B.E.", "period": "2023 - 2027"}],
        "experience": [{"title": "Backend Intern | Acme", "details": "Built ETL pipelines and REST API services"}],
        "projects": [{"title": "Voice notes app", "details": "Speech recognition with a transformer language model"}],
        "preferred_domains": ["AI/ML", "FinTech"], "preferred_locations": ["Bangalore"]}


def set_profile(client, data):
    assert client.put("/api/profile", json=data).status_code == 200


def by_name(client, name, **params):
    return client.get("/api/founders", params={"q": name, **params}).json()["items"]


# ---- seeding ----
def test_seed_is_idempotent_and_clean(client):
    with SessionLocal() as db:
        before = [db.scalar(select(func.count()).select_from(m)) for m in (Startup, Founder, FounderSource)]
        seed.run(db)
        seed.run(db)
        after = [db.scalar(select(func.count()).select_from(m)) for m in (Startup, Founder, FounderSource)]
        assert before == after and before[0] >= 30
        # no emails stored, verified records always have sources
        assert all(f.public_email is None for f in db.scalars(select(Founder)))
        for f in db.scalars(select(Founder)):
            if f.verification_status == "verified":
                assert f.sources
            if f.linkedin_url:
                assert f.sources
        for s in db.scalars(select(Startup)):
            if s.verification_status == "verified":
                assert s.source_urls
            else:
                assert s.stage is None and s.last_checked is None


def test_seed_rejects_verified_record_without_sources():
    import pytest
    bad = [{"name": "X", "verification": "verified", "sources": [], "founders": []}]
    with pytest.raises(AssertionError):
        seed.validate(bad)


# ---- search and filters ----
def test_search_by_founder_and_startup_name(client):
    assert [c["name"] for c in by_name(client, "ritesh")] == ["Ritesh Arora"]
    assert {c["startup"]["name"] for c in by_name(client, "postman")} == {"Postman"}
    assert len(by_name(client, "postman")) == 3
    assert by_name(client, "zzzz-nothing") == []


def test_domain_location_stage_filters(client):
    fin = client.get("/api/founders", params={"domain": "FinTech"}).json()["items"]
    assert fin and all(c["startup"]["domain"] == "FinTech" for c in fin)
    blr = client.get("/api/founders", params={"location": "Bangalore"}).json()["items"]
    assert blr and all(c["startup"]["location"] == "Bengaluru" for c in blr)  # alias handled
    both = client.get("/api/founders", params={"domain": "AI/ML", "location": "Mumbai"}).json()["items"]
    assert {c["startup"]["name"] for c in both} == {"Haptik"}
    a = client.get("/api/founders", params={"stage": "Series A"}).json()["items"]
    assert {c["startup"]["name"] for c in a} == {"Sarvam AI"}
    v = client.get("/api/founders", params={"verification": "verified"}).json()
    assert v["total"] == 9 and all(c["verification_status"] == "verified" for c in v["items"])
    assert client.get("/api/founders", params={"verification": "bogus"}).status_code == 422
    f = client.get("/api/founders/filters").json()
    assert "unknown" in f["stages"] and f["verified_founders"] == 9


# ---- matching (pure) ----
STARTUP = {"domain": "AI/ML", "location": "Bengaluru", "tags": ["speech", "nlp", "llm", "ml"]}
FOUNDER = {"education": ["B.Tech, IIT Bombay"], "experience": []}


def test_score_uses_weights_and_normalises_over_available_data():
    only_domain = {**EMPTY, "preferred_domains": ["AI/ML"]}
    m = matching.score_match(only_domain, FOUNDER, STARTUP)
    assert m["score"] == 100 and m["coverage"] == 25  # only domain (25%) was scoreable, nothing else penalised
    wrong = matching.score_match({**EMPTY, "preferred_domains": ["EdTech"]}, FOUNDER, STARTUP)
    assert wrong["score"] == 0
    both = matching.score_match({**EMPTY, "preferred_domains": ["AI/ML"], "preferred_locations": ["Chennai"]}, FOUNDER, STARTUP)
    assert both["score"] == round(100 * 25 / 35) and both["coverage"] == 35  # domain match, location miss


def test_missing_information_earns_no_points():
    m = matching.score_match(EMPTY, FOUNDER, STARTUP)
    assert m["score"] is None and m["coverage"] == 0
    assert all(not c["available"] for c in m["components"]) and len(m["missing"]) >= 4
    no_tags = matching.score_match({**EMPTY, "skills": ["Python"]}, FOUNDER, {"domain": "Unknown", "location": "", "tags": []})
    assert not next(c for c in no_tags["components"] if c["key"] == "skills")["available"]


def test_explanations_name_the_evidence():
    p = {**FULL, "college": "", "education": [{"institution": "Indian Institute of Technology Bombay", "degree": "", "period": ""}]}
    m = matching.score_match(p, FOUNDER, STARTUP)
    comps = {c["key"]: c for c in m["components"]}
    assert comps["domain"]["score"] == 100 and comps["location"]["score"] == 100  # Bangalore == Bengaluru
    assert "Voice notes app" in [r["title"] for r in m["relevant_projects"]]
    assert comps["education_experience"]["score"] is not None and "Shared institution" in comps["education_experience"]["detail"]
    assert m["reasons"] and any("preferred domains" in r for r in m["reasons"])
    assert 0 < m["score"] <= 100 and m["coverage"] == 100


def test_institution_matching_avoids_false_positives():
    assert matching.shares_institution(["IIT Bombay"], ["B.Tech, IIT Delhi"]) is None
    assert matching.shares_institution(["Indian Institute of Technology Bombay"], ["B.Tech, IIT Bombay"]) == "B.Tech, IIT Bombay"
    assert matching.shares_institution(["KLE Technological University"], ["PhD, ETH Zurich"]) is None


# ---- API with real profile ----
def test_ranking_uses_saved_profile_and_empty_profile_has_no_scores(client):
    set_profile(client, EMPTY)
    r = client.get("/api/founders").json()
    assert r["profile_has_data"] is False and all(c["match"]["score"] is None for c in r["items"])
    set_profile(client, FULL)
    r = client.get("/api/founders").json()
    scores = [c["match"]["score"] for c in r["items"]]
    assert r["profile_has_data"] and scores == sorted(scores, reverse=True) and scores[0] > scores[-1]
    top = r["items"][0]
    assert top["startup"]["domain"] in ("AI/ML", "FinTech") and top["match"]["reasons"]
    assert client.get("/api/founders", params={"min_score": 90}).json()["total"] <= r["total"]
    # incomplete profile: only domains chosen -> coverage 25, score from domain alone
    set_profile(client, {**EMPTY, "preferred_domains": ["EdTech"]})
    items = client.get("/api/founders").json()["items"]
    assert items[0]["startup"]["domain"] == "EdTech" and items[0]["match"]["coverage"] == 25 and items[0]["match"]["score"] == 100
    assert client.get("/api/overview").json()["recommended_founders"] > 0


def test_founder_detail_and_sources(client):
    set_profile(client, FULL)
    pid = by_name(client, "Vivek Raghavan")[0]["id"]
    d = client.get(f"/api/founders/{pid}").json()
    assert d["verification_status"] == "verified" and d["last_checked"] == "2026-12-05"
    assert d["founder_sources"] and d["startup_sources"] and all(s["url"].startswith("https://") for s in d["founder_sources"])
    assert d["match"]["components"] and d["education"]
    unv = client.get(f"/api/founders/{by_name(client, 'Nithin Kamath')[0]['id']}").json()
    assert unv["verification_status"] == "unverified" and unv["founder_sources"] == [] and unv["startup"]["stage"] is None
    assert client.get("/api/founders/999999").status_code == 404
    kane = client.get(f"/api/founders/{by_name(client, 'Abhijit Kane')[0]['id']}").json()
    assert kane["linkedin_url"] and kane["field_status"]["linkedin"] == "listed"


def test_similar_founders(client):
    pid = by_name(client, "Harshil Mathur")[0]["id"]
    sim = client.get(f"/api/founders/{pid}/similar").json()
    assert sim and all(s["founder"]["startup"]["name"] != "Razorpay" for s in sim)
    assert sim[0]["similarity"] >= sim[-1]["similarity"] and sim[0]["why"]
    assert client.get("/api/founders/999999/similar").status_code == 404


def test_save_unsave_and_persistence(client):
    fid = by_name(client, "Tarun Mehta")[0]["id"]
    assert client.get("/api/saved").json() == []
    assert client.post(f"/api/saved/{fid}").status_code == 204
    assert client.post(f"/api/saved/{fid}").status_code == 204  # idempotent
    assert client.post("/api/saved/999999").status_code == 404
    saved = client.get("/api/saved").json()
    assert [s["id"] for s in saved] == [fid] and saved[0]["saved"] is True
    assert client.get("/api/overview").json()["saved_founders"] == 1
    with TestClient(app) as fresh:  # new app instance, same database: "refresh"
        assert [s["id"] for s in fresh.get("/api/saved").json()] == [fid]
        assert fresh.get(f"/api/founders/{fid}").json()["saved"] is True
    assert client.delete(f"/api/saved/{fid}").status_code == 204
    assert client.delete(f"/api/saved/{fid}").status_code == 204
    assert client.get("/api/saved").json() == []
