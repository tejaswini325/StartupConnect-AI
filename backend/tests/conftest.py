import os
import tempfile

# Use an isolated database for every test run; must be set before the app is imported.
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"

import pymupdf  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

RESUME_LINES = [
    "ASHA VERMA",
    "asha.verma@example.com | +91 90000 00000 | Hubballi, Karnataka",
    "EDUCATION",
    "Example Institute of Technology, Hubballi",
    "B.E. Computer Science (Artificial Intelligence) 2023 – 2027",
    "CGPA: 9.1",
    "Example Public School",
    "Class XII (CBSE) 2022",
    "SKILLS",
    "Languages: Python, Java, SQL",
    "Frameworks: FastAPI, React (Vite, Tailwind CSS), Spring Boot",
    "EXPERIENCE",
    "Backend Developer Intern | Acme Data Pvt Ltd | Jun 2025 – Aug 2025",
    "• Built ETL pipelines that load partner CRM data into PostgreSQL",
    "• Reduced nightly job time from 40 to 12 minutes",
    "PROJECTS",
    "Meal Planner | Python, FastAPI",
    "• Generates weekly meal plans within a budget using a constraint solver",
    "• Deployed on a free hosting tier",
    "ACHIEVEMENTS",
    "Top 10 in a college hackathon",
    "INTERESTS",
    "Open source, Distributed systems, Chess",
]


def make_pdf(lines: list[str]) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=10)
        y += 14
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def resume_pdf() -> bytes:
    return make_pdf(RESUME_LINES)


@pytest.fixture(scope="module", autouse=True)
def clean_user_state(client):
    """Each test module starts with an empty profile and nothing saved (founder dataset is kept)."""
    from sqlalchemy import delete

    from app.core.database import SessionLocal
    from app.models import EmailDraft, OutreachEvent, OutreachRecord, SavedFounder, UserProfile

    with SessionLocal() as db:
        for m in (OutreachEvent, SavedFounder, OutreachRecord, EmailDraft):
            db.execute(delete(m))
        db.execute(delete(UserProfile))
        db.add(UserProfile(id=1))
        db.commit()
    yield
