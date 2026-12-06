"""PDF resume -> structured profile fields.

Rule-based on purpose: it is deterministic, free, explainable, and never invents content.
Anything it cannot find is left empty and reported in `not_found` so the user fills it in.
"""
import re

import pymupdf

from app.core.constants import MAX_PDF_PAGES, MAX_RESUME_TEXT_CHARS
from app.schemas.profile import EducationItem, EntryItem, ParsedResume


class ResumeError(Exception):
    """Raised for files we can't read; the message is shown to the user."""


# ---------- text extraction ----------

def extract_text(data: bytes) -> tuple[str, int]:
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise ResumeError("This file couldn't be opened as a PDF. It may be corrupted.")
    with doc:
        if doc.needs_pass:
            raise ResumeError("This PDF is password-protected. Remove the password and upload it again.")
        if doc.page_count > MAX_PDF_PAGES:
            raise ResumeError(f"This PDF has {doc.page_count} pages. Resumes are limited to {MAX_PDF_PAGES} pages.")
        try:
            pages = [p.get_text("text") for p in doc]
        except Exception:
            raise ResumeError("Text couldn't be read from this PDF. It may be corrupted.")
        count = doc.page_count
    text = _normalise("\n".join(pages))
    if len(text) < 40:
        raise ResumeError(
            "No selectable text found. This looks like a scanned or image-only PDF. "
            "Export your resume as a text PDF, or fill in the fields manually."
        )
    return text[:MAX_RESUME_TEXT_CHARS], count


BULLETS = "•▪●○◦■□►➢✓-–—*·\uf0b7\uf0a7\uf076"


def _normalise(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    return "\n".join(lines).strip()


# ---------- sections ----------

SECTION_ALIASES = {
    "education": {"education", "academic background", "academics", "education qualifications", "educational qualifications", "academic qualifications"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tech stack", "technical proficiencies", "skills and tools", "skills tools"},
    "experience": {"experience", "work experience", "professional experience", "internships", "internship experience", "internship", "employment", "work history", "industry experience"},
    "projects": {"projects", "personal projects", "academic projects", "key projects", "selected projects", "project work"},
    "interests": {"interests", "hobbies", "interests hobbies", "hobbies interests", "areas of interest", "research interests"},
}
OTHER_HEADINGS = {
    "achievements", "accomplishments", "certifications", "certificates", "awards", "publications", "research",
    "summary", "objective", "career objective", "profile", "professional summary", "extracurricular", "extracurricular activities",
    "volunteering", "leadership", "positions of responsibility", "references", "declaration", "languages", "courses", "coursework",
    "honors", "honours and awards", "contact", "links",
}


def _heading_key(line: str) -> str | None:
    if len(line) > 45 or not line:
        return None
    norm = re.sub(r"[^a-z ]+", " ", line.lower().replace("&", " ")).split()
    norm = " ".join(norm)
    for key, aliases in SECTION_ALIASES.items():
        if norm in aliases:
            return key
    if norm in OTHER_HEADINGS:
        return "other"
    return None


def split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    header: list[str] = []
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.split("\n"):
        if not line:
            continue
        key = _heading_key(line)
        if key:
            current = key
            if key != "other":
                sections.setdefault(key, [])
            continue
        if current is None:
            header.append(line)
        elif current != "other":
            sections[current].append(line)
    return header, sections


# ---------- field extractors ----------

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z.'’-]*(?: [A-Za-z][A-Za-z.'’-]*){1,3}$")
NOT_A_NAME = re.compile(r"resume|curriculum|vitae|engineer|developer|student|intern|university|college|institute", re.I)


def extract_email(text: str) -> str:
    m = EMAIL_RE.search(text)
    return m.group(0) if m else ""


def extract_name(header: list[str], all_lines: list[str]) -> str:
    for line in (header or all_lines)[:6]:
        if EMAIL_RE.search(line) or any(c.isdigit() for c in line):
            continue
        if NAME_RE.match(line) and not NOT_A_NAME.search(line) and _heading_key(line) is None:
            return line.title() if line.isupper() else line
    return ""


INSTITUTION_RE = re.compile(r"\b(university|institute|college|school|academy|iit|nit|iiit|bits|polytechnic|vidyalaya)\b|technological", re.I)
DEGREE_RE = re.compile(
    r"\b(b\.?\s?e\.?|b\.?\s?tech|m\.?\s?tech|bachelor|master|b\.?\s?sc|m\.?\s?sc|mba|bca|mca|ph\.?\s?d|diploma|"
    r"puc|higher secondary|class\s?(?:x|xii|10|12)|cbse|icse|isc|hsc|ssc|intermediate)\b",
    re.I,
)
PERIOD_RE = re.compile(r"\b(?:19|20)\d{2}\b(?:\s*(?:-|–|—|·|to)\s*(?:(?:19|20)\d{2}|present|ongoing|current))?", re.I)
FRAGMENT_SPLIT = re.compile(r"\s+[|•·–—-]\s+|\s*[|•·]\s*")


def parse_education(lines: list[str]) -> list[EducationItem]:
    items: list[dict] = []
    cur: dict = {}

    def push():
        nonlocal cur
        if cur.get("institution") or cur.get("degree"):
            items.append(cur)
        cur = {}

    for line in lines:
        line = line.lstrip(BULLETS + " ")
        # Take the year range out first so "2022 - 2026" isn't split on its dash.
        period = PERIOD_RE.search(line)
        if period:
            line = (line[: period.start()] + " " + line[period.end():]).strip(" ,;|-–—()")
        for frag in FRAGMENT_SPLIT.split(line):
            frag = frag.strip(" ,;()-–—")
            if not frag:
                continue
            is_inst = bool(INSTITUTION_RE.search(frag))
            is_deg = bool(DEGREE_RE.search(frag))
            if is_inst and not is_deg:
                if cur.get("institution"):
                    push()
                cur["institution"] = frag
            elif is_deg:
                if cur.get("degree"):
                    push()
                cur["degree"] = frag
                if is_inst and not cur.get("institution"):
                    cur["institution"] = frag
        if period and cur and not cur.get("period"):
            cur["period"] = period.group(0)
    push()
    return [EducationItem(**i) for i in items[:10]]


def split_list(lines: list[str]) -> list[str]:
    out, seen = [], set()
    for line in lines:
        line = line.lstrip(BULLETS + " ")
        if ":" in line and line.index(":") <= 35:
            line = line.split(":", 1)[1]
        line = re.sub(r"[()]", ",", line)
        for part in re.split(r"[,;|•·\u2022]", line):
            part = part.strip(" .-–—" + BULLETS)
            if 1 < len(part) <= 40 and re.search(r"[A-Za-z]", part) and part.lower() not in seen:
                seen.add(part.lower())
                out.append(part)
    return out[:60]


SKILL_VOCAB = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C", "Go", "Rust", "SQL", "R", "Kotlin", "Swift",
    "React", "Next.js", "Node.js", "Express", "Django", "Flask", "FastAPI", "Spring Boot", "HTML", "CSS", "Tailwind CSS",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Kafka", "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Git", "Linux",
    "TensorFlow", "PyTorch", "scikit-learn", "Pandas", "NumPy", "OpenCV", "NLP", "Machine Learning", "Deep Learning", "RAG", "LLM",
    "Power BI", "Tableau", "Spark", "Hadoop", "Airflow", "ETL", "GraphQL", "REST",
]


def vocab_skills(text: str) -> list[str]:
    found = []
    for s in SKILL_VOCAB:
        if re.search(rf"(?<![A-Za-z0-9+#.]){re.escape(s)}(?![A-Za-z0-9+#])", text, re.I if len(s) > 3 else 0):
            found.append(s)
    return found


DATE_HINT = re.compile(r"\b(?:19|20)\d{2}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|present", re.I)


def parse_entries(lines: list[str]) -> list[EntryItem]:
    """Group lines into entries: non-bullet lines form the title, bullet lines form details."""
    entries: list[dict] = []
    cur: dict | None = None
    for line in lines:
        is_bullet = line[0] in BULLETS
        text = line.lstrip(BULLETS + " ").strip()
        if not text:
            continue
        if is_bullet:
            if cur is None:
                cur = {"title": [], "details": []}
                entries.append(cur)
            cur["details"].append(text)
        elif cur is not None and cur["details"]:
            if text[0].islower() or not (len(text) < 100 and (DATE_HINT.search(text) or len(text) < 60)):
                cur["details"][-1] += " " + text  # wrapped bullet line
            else:
                cur = {"title": [text], "details": []}
                entries.append(cur)
        elif cur is not None and len(cur["title"]) < 2 and (DATE_HINT.search(text) or len(text) < 80):
            cur["title"].append(text)
        elif cur is None or not cur["details"]:
            if cur is None:
                cur = {"title": [text], "details": []}
                entries.append(cur)
            else:
                cur["details"].append(text)
    return [
        EntryItem(title=" | ".join(e["title"])[:250], details="\n".join(e["details"])[:1500])
        for e in entries[:12]
        if e["title"] or e["details"]
    ]


# ---------- entry point ----------

def parse_resume(data: bytes) -> ParsedResume:
    text, pages = extract_text(data)
    lines = [ln for ln in text.split("\n") if ln]
    header, sections = split_sections(text)

    education = parse_education(sections.get("education", []))
    college = next((e.institution for e in education if e.institution), "")
    skills = split_list(sections["skills"]) if sections.get("skills") else vocab_skills(text)
    experience = parse_entries(sections.get("experience", []))
    projects = parse_entries(sections.get("projects", []))
    interests = split_list(sections.get("interests", []))

    parsed = ParsedResume(
        name=extract_name(header, lines),
        email=extract_email(text),
        college=college,
        education=education,
        skills=skills,
        experience=experience,
        projects=projects,
        interests=interests,
        resume_text=text,
        pages=pages,
        not_found=[],
    )
    labels = {
        "name": "name", "email": "email", "college": "college", "education": "education",
        "skills": "skills", "experience": "experience", "projects": "projects", "interests": "interests",
    }
    parsed.not_found = [label for key, label in labels.items() if not getattr(parsed, key)]
    return parsed
