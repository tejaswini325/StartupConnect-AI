import pymupdf


def upload(client, data: bytes, name="resume.pdf"):
    return client.post("/api/profile/resume", files={"file": (name, data, "application/pdf")})


def test_empty_profile_is_zero_percent(client):
    r = client.get("/api/profile")
    assert r.status_code == 200
    body = r.json()
    assert body["completion"]["percent"] == 0
    assert body["has_resume"] is False


def test_parse_resume_extracts_fields(client, resume_pdf):
    r = upload(client, resume_pdf)
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["name"] == "Asha Verma"
    assert p["email"] == "asha.verma@example.com"
    assert p["college"] == "Example Institute of Technology, Hubballi"
    assert p["education"][0]["period"] == "2023 · 2027"  # built-in PDF font renders the en dash as a middle dot
    assert len(p["education"]) == 2
    assert {"Python", "Java", "SQL", "FastAPI", "React", "Tailwind CSS", "Spring Boot"} <= set(p["skills"])
    assert p["experience"][0]["title"].startswith("Backend Developer Intern")
    assert "ETL pipelines" in p["experience"][0]["details"]
    assert p["projects"][0]["title"].startswith("Meal Planner")
    assert p["interests"] == ["Open source", "Distributed systems", "Chess"]
    assert p["not_found"] == []
    # parsing alone must not persist anything
    assert client.get("/api/profile").json()["name"] == ""


def test_save_and_reload(client, resume_pdf):
    parsed = upload(client, resume_pdf).json()
    payload = {k: parsed[k] for k in ["name", "email", "college", "education", "skills", "experience", "projects", "interests", "resume_text"]}
    payload.update(career_goals="Backend internship in a data-heavy startup", preferred_domains=["AI/ML", "FinTech"], preferred_locations=["Bengaluru", "Remote"])
    payload["skills"] = payload["skills"] + ["Kafka"]  # user edit
    r = client.put("/api/profile", json=payload)
    assert r.status_code == 200, r.text
    again = client.get("/api/profile").json()
    assert again["name"] == "Asha Verma"
    assert "Kafka" in again["skills"]
    assert again["preferred_domains"] == ["AI/ML", "FinTech"]
    assert again["has_resume"] is True
    assert again["completion"]["percent"] == 100
    ov = client.get("/api/overview").json()
    assert ov["profile_completion"] == 100 and ov["profile_complete"] is True


def test_save_without_resume_text_keeps_existing(client):
    cur = client.get("/api/profile").json()
    body = {k: cur[k] for k in ["name", "email", "college", "education", "skills", "experience", "projects", "interests", "career_goals", "preferred_domains", "preferred_locations"]}
    body["career_goals"] = "Changed"
    assert client.put("/api/profile", json=body).status_code == 200
    assert client.get("/api/profile").json()["has_resume"] is True


def test_validation_rejects_bad_input(client):
    assert client.put("/api/profile", json={"email": "not-an-email"}).status_code == 422
    assert client.put("/api/profile", json={"preferred_domains": ["Crypto"]}).status_code == 422
    assert client.put("/api/profile", json={"skills": ["x" * 80]}).status_code == 422


def test_upload_rejections(client):
    assert upload(client, b"hello", "notes.txt").status_code == 415
    assert upload(client, b"MZ not a pdf at all", "resume.pdf").status_code == 415
    assert upload(client, b"%PDF-1.4 garbage garbage", "resume.pdf").status_code == 422
    assert upload(client, b"", "resume.pdf").status_code == 422
    big = b"%PDF-1.4\n" + b"0" * (5 * 1024 * 1024 + 10)
    assert upload(client, big, "resume.pdf").status_code == 413


def test_scanned_pdf_without_text_is_rejected(client):
    doc = pymupdf.open()
    doc.new_page()
    data = doc.tobytes()
    r = upload(client, data)
    assert r.status_code == 422
    assert "No selectable text" in r.json()["detail"]


def test_options(client):
    o = client.get("/api/profile/options").json()
    assert "AI/ML" in o["domains"] and o["max_upload_mb"] == 5


def test_alternate_resume_layout(client):
    from conftest import make_pdf
    lines = [
        "Rohan Iyer", "Computer Science Student", "rohan.iyer@example.org",
        "Education", "National Institute of Technology, Surathkal", "B.Tech in Information Technology | 2022 - 2026",
        "Technical Skills", "Python, C++, React, Docker, PostgreSQL",
        "Work Experience", "Software Engineering Intern, Beta Labs (May 2025 - Jul 2025)",
        "\u25cf Wrote REST APIs in Flask for an internal tool that was used by", "the support team every day",
        "Projects", "Chat Analyzer - NLP", "\u25cf Classified support chats with scikit-learn",
    ]
    p = upload(client, make_pdf(lines)).json()
    assert p["name"] == "Rohan Iyer"
    assert p["education"] == [{"degree": "B.Tech in Information Technology", "institution": "National Institute of Technology, Surathkal", "period": "2022 - 2026"}]
    assert p["experience"][0]["details"] == "Wrote REST APIs in Flask for an internal tool that was used by the support team every day"
    assert p["interests"] == [] and p["not_found"] == ["interests"]
