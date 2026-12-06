"""Deterministic, fact-grounded cold email generator (no LLM, nothing random).

Every sentence comes from a fact in the user's saved profile or the founder/startup record, and each
fact is returned in `facts_used` with its source URLs. For founders/startups that are not source-verified,
the email makes NO product, mission or background claims: only the company name and domain label.
"""
import re

from app.models import Founder, SavedFounder  # noqa: F401
from app.services import matching

MIN_WORDS, MAX_WORDS = 100, 160


class EmailGenError(Exception):
    pass


def _first(n: str) -> str:
    return (n.split() or [n])[0]


def _lf(s: str) -> str:
    """Lower-case the first letter, but leave acronyms such as "API platform" alone."""
    w = (s.split() or [""])[0]
    return s if len(w) > 1 and w[1:] != w[1:].lower() else s[:1].lower() + s[1:]


def _balance(text: str) -> str:
    """Resume parsing can cut a degree off mid-bracket: close it so the sentence reads properly."""
    return text + ")" * max(0, text.count("(") - text.count(")"))


DOMAIN_PHRASE = {
    "AI/ML": "AI and machine learning", "Developer Tools": "developer tools", "SaaS": "SaaS", "FinTech": "fintech",
    "HealthTech": "healthtech", "EdTech": "edtech", "ClimateTech": "climate tech", "Enterprise Tech": "enterprise technology",
}


def _join(items: list[str]) -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _article(phrase: str) -> str:
    w = (phrase.split() or [""])[0]
    if len(w) > 1 and w.isupper() and w[0] in "FHLMNRSX":
        return "an"
    return "an" if w[:1].lower() in "aeiou" else "a"


def _wc(text: str) -> int:
    return len(text.split())


FOUNDER_PREFIXES = ("previously worked at ", "worked at ", "co-founded ", "founded ", "led ")


def founder_clause(fact: str) -> str | None:
    f = fact.strip().rstrip(".")
    return "you " + _lf(f) if f.lower().startswith(FOUNDER_PREFIXES) else None


def parse_role(title: str) -> tuple[str, str] | None:
    """Pull (role, organisation) out of lines like 'Role | Org | Dates', 'Role, Org (May 2025 - Jul 2025)' or
    'Role at Org'. Anything it can't read cleanly is not used in the email."""
    t = re.sub(r"\([^)]*\)", "", title or "").strip()
    parts = [p.strip(" ,-") for p in re.split(r"\s*\|\s*|,\s+|\s+at\s+|\s+[-–—]\s+", t) if p.strip(" ,-")]
    if not parts or re.search(r"\d", parts[0]) or len(parts[0]) > 60:
        return None
    org = parts[1] if len(parts) > 1 and not re.search(r"\d", parts[1]) and len(parts[1]) <= 60 else ""
    return parts[0], org


def _sources(rows: list[dict], n: int = 2) -> list[dict]:
    return [{"url": r["url"], "title": r["title"]} for r in rows[:n]]


def generate(profile: dict, founder: Founder, variant: int = 0) -> dict:
    name = (profile.get("name") or "").strip()
    if not name:
        raise EmailGenError("Add your name in My Profile before generating an email.")
    s = founder.startup
    verified = founder.verification_status == "verified" and s.verification_status == "verified"
    v = variant % 4
    f_dict = {"education": founder.education or [], "experience": founder.experience or []}
    st_dict = {"domain": s.domain, "location": s.location, "tags": s.tags or []}
    match = matching.score_match(profile, f_dict, st_dict)
    startup_sources = _sources(s.source_urls or [])
    founder_sources = _sources([{"url": x.url, "title": x.title} for x in founder.sources])
    facts: list[dict] = []

    def fact(kind, text, sources=()):
        facts.append({"kind": kind, "text": text, "sources": list(sources)})

    overlap_c = sorted({c for p in match["relevant_projects"] for c in p["matched"]})
    focus = matching._label(set(overlap_c[:2])) if overlap_c else DOMAIN_PHRASE.get(s.domain, s.domain)

    # --- user background
    edu = next((e for e in profile.get("education") or [] if e.get("degree") or e.get("institution")), None)
    degree = _balance((edu or {}).get("degree", "").strip())
    college = ((edu or {}).get("institution") or profile.get("college") or "").strip()
    if degree and college:
        who = f"studying {degree} at {college}"
    elif college:
        who = f"studying at {college}"
    elif degree:
        who = f"studying {degree}"
    else:
        who = ""
    if who:
        fact("user_education", f"{degree + ' at ' if degree else ''}{college}".strip() or who)
    intro = f"I'm {name}" + (f", {who}." if who else ".")

    # --- opening
    domain = DOMAIN_PHRASE.get(s.domain, s.domain)
    if verified:
        desc = _lf(s.description.rstrip("."))
        openings = [
            f"I've been reading about {s.name} ({desc}) and wanted to reach out directly.",
            f"{s.name} ({desc}) caught my attention, so I'm writing to introduce myself.",
            f"I came across {s.name} ({desc}) while exploring startups in {domain}.",
            f"Hello, I wanted to get in touch about {s.name} ({desc}).",
        ]
        fact("startup_description", f"{s.name}: {s.description}", startup_sources)
    else:
        openings = [
            f"I'm interested in startups in {domain} and wanted to reach out about {s.name}.",
            f"I came across {s.name} while exploring startups in {domain} and wanted to introduce myself.",
            f"I'm writing to introduce myself because I'm interested in startups in {domain}, like {s.name}.",
            f"Hello, I wanted to get in touch about {s.name} and the {domain} space.",
        ]
        fact("domain", f"{s.name} is listed under {s.domain} (record not yet source-verified).")
    opening = openings[v]

    # --- common ground (each item has a priority; lowest priority is dropped first if too long)
    ground: list[tuple[int, str]] = []
    proj = (match["relevant_projects"] or [None])[0]
    if proj:
        c = matching._label(set(proj["matched"]))
        tail = f"so {s.name}'s focus on {focus} is directly relevant to me." if verified else f"which is why {domain} interests me."
        ground.append((3, f"I built \"{proj['title']}\", which involves {c}, {tail}"))
        fact("user_project", f"Project \"{proj['title']}\" relates to {c}.")
    elif (profile.get("projects") or []) and (profile["projects"][0].get("title") or "").strip():
        title = profile["projects"][0]["title"].strip()
        ground.append((2, f"One project I've worked on is \"{title}\"."))
        fact("user_project", f"Project \"{title}\" (listed in your profile; not tied to this startup).")
    skills = match["overlapping_skills"][:4] or (profile.get("skills") or [])[:3]
    if skills:
        lead = "My strongest overlap with this area is in" if match["overlapping_skills"] else "My toolkit includes"
        ground.append((2, f"{lead} {_join(skills)}."))
        fact("user_skills", f"Skills: {', '.join(skills)}" + (" (map to this startup's focus areas)" if match["overlapping_skills"] else ""))
    role = next((parse_role(e.get("title", "")) for e in profile.get("experience") or [] if parse_role(e.get("title", ""))), None)
    if role:
        r, org = role
        ground.append((1, f"I've also worked as {_article(r)} {r}" + (f" at {org}." if org else ".")))
        fact("user_experience", f"{r}" + (f" at {org}" if org else ""))
    if verified:
        for ex in founder.experience or []:
            clause = founder_clause(ex)
            if clause:
                ground.append((0, f"I also read that {clause}."))
                fact("founder_background", ex, founder_sources)
                break

    # --- reason and request
    goal = " ".join((profile.get("career_goals") or "").split()).rstrip(".")
    goal_ok = 0 < len(goal) <= 140
    if goal_ok:
        reason = f"What I'm looking for: {goal}."
        fact("user_goal", goal)
    else:
        reason = f"I'd like to learn from people building products in {domain}."
    wants_intern = "intern" in goal.lower()
    requests = (
        [
            "Would you be open to a brief 15-minute call, or could you point me to the right person to speak with about internship opportunities?",
            "If it's useful, I'd welcome a short 15-minute call to ask about internship opportunities, or a pointer to the right person.",
        ]
        if wants_intern
        else [
            "Would you be open to a brief 15-minute call to hear how you got started?",
            "If you have 15 minutes, I'd value a short conversation, or a pointer to someone who could help.",
        ]
    )
    request = requests[v % 2]

    sign = [name] + ([f"{degree}, {college}" if degree and college else (college or degree)] if (college or degree) else [])
    closing = "Thank you for your time.\n\nBest regards,\n" + "\n".join(sign)
    greeting = f"Hi {_first(founder.name)},"

    def build(items):
        p2 = " ".join(t for _, t in items)
        paras = [greeting, f"{opening} {intro}", p2, f"{reason} {request}", closing]
        return "\n\n".join(p for p in paras if p)

    items = list(ground)
    body = build(items)
    while _wc(body) > MAX_WORDS and items:
        items.remove(min(items, key=lambda x: x[0]))
        body = build(items)
    kept = {t for _, t in items}
    if len(kept) < len(ground):  # keep the facts panel truthful: only list what the email actually uses
        facts[:] = [f for f in facts if not (f["kind"] == "founder_background" and not any("I also read" in k for k in kept))
                    and not (f["kind"] == "user_experience" and not any(k.startswith("I've also worked") for k in kept))
                    and not (f["kind"] == "user_skills" and not any(k.startswith(("My strongest", "My toolkit")) for k in kept))
                    and not (f["kind"] == "user_project" and not any("\"" in k and k.startswith(("I built", "One project")) for k in kept))]

    focus_subj = focus
    who_subj = "a student" if who else "someone"
    short_college = college if 0 < len(college) <= 32 else ""
    subjects = [
        f"Question about {s.name} from {who_subj} interested in {focus_subj}",
        f"{name}{' (' + short_college + ')' if short_college else ''}: a short question about {s.name}",
        f"Interested in {focus_subj} at {s.name}",
        f"Introduction from {name}: {focus_subj} and {s.name}",
    ]
    wc = _wc(body)
    warnings = []
    if not verified:
        warnings.append("This founder's record isn't source-verified, so the email only mentions the company name and domain. Verify the details before sending anything real.")
    if wc < MIN_WORDS:
        warnings.append(f"The email is {wc} words. Add projects, skills or a career objective to your profile for more specific, relevant content.")
    if not goal_ok and profile.get("career_goals"):
        warnings.append("Your career objective is longer than 140 characters, so it was left out. Shorten it in My Profile to include it.")
    if not match["relevant_projects"]:
        warnings.append("None of your projects relate to this startup, so no project is mentioned.")
    return {"subject": subjects[v], "body": body, "facts_used": facts, "variant": variant, "warnings": warnings,
            "word_count": wc, "founder_verified": verified}
