"""Explainable founder matching. Pure functions over plain dicts; no LLM, no randomness.

score = 100 * sum(weight_i * score_i) / sum(weight_i)   over the components that have data on BOTH sides.
A component with missing data is left out and reported in `missing`; it never earns (or loses) points.
"""
import re

WEIGHTS = {"skills": 25, "education_experience": 20, "domain": 25, "projects": 20, "location": 10}
LABELS = {
    "skills": "Technical skill overlap",
    "education_experience": "Education and experience",
    "domain": "Startup domain",
    "projects": "Projects and product relevance",
    "location": "Location",
}
SKILL_FULL_MARKS = 3   # distinct overlapping focus areas for a full skills score
PROJECT_FULL_MARKS = 2
EXPERIENCE_FULL_MARKS = 2

# Focus areas. Startup `tags` use these names (inferred from the public product description);
# user skills, experience and projects are mapped onto them by keyword.
CONCEPTS = {
    "ml": ["machine learning", "ml", "deep learning", "pytorch", "tensorflow", "scikit-learn", "sklearn", "neural network", "few-shot", "classification", "data science"],
    "nlp": ["nlp", "natural language", "text classification", "language model", "transformer", "transformers", "chatbot", "rag", "retrieval"],
    "llm": ["llm", "llms", "large language model", "gpt", "langchain", "generative ai", "genai", "rag"],
    "speech": ["speech", "voice", "asr", "tts", "gesture-to-text", "speech recognition"],
    "computer-vision": ["computer vision", "opencv", "cnn", "yolo", "image processing", "gesture recognition", "vision"],
    "data-engineering": ["etl", "data pipeline", "data pipelines", "kafka", "spark", "hadoop", "hive", "hiveql", "airflow", "informatica"],
    "databases": ["sql", "postgresql", "postgres", "mysql", "mongodb", "redis", "sqlite", "database", "nosql"],
    "backend": ["backend", "spring boot", "fastapi", "flask", "django", "node", "node.js", "express", "microservices", "java"],
    "api": ["api", "apis", "rest api", "graphql", "openapi"],
    "frontend": ["react", "javascript", "typescript", "frontend", "html", "css", "tailwind", "vue"],
    "devops-cloud": ["docker", "kubernetes", "aws", "gcp", "azure", "ci/cd", "devops", "prometheus", "grafana", "terraform"],
    "analytics": ["power bi", "tableau", "analytics", "dashboard", "dashboards", "visualization", "business intelligence"],
    "testing": ["testing", "test automation", "qa", "selenium"],
    "payments": ["payment", "payments", "upi", "checkout", "settlement", "billing"],
    "trading": ["trading", "stock", "stocks", "portfolio", "brokerage", "investing", "quant"],
    "healthcare": ["health", "healthcare", "medical", "clinical", "patient", "wellness"],
    "education": ["education", "edtech", "learning platform", "students", "tutoring", "course"],
    "energy-mobility": ["electric vehicle", "ev", "battery", "energy", "solar", "mobility", "climate", "emission"],
    "security-compliance": ["security", "compliance", "soc 2", "iso 27001", "cybersecurity"],
    "crm-marketing": ["crm", "marketing", "customer engagement", "customer support"],
}
CONCEPT_LABELS = {
    "ml": "machine learning", "nlp": "NLP", "llm": "LLMs", "speech": "speech and voice", "computer-vision": "computer vision",
    "data-engineering": "data engineering", "databases": "databases", "backend": "backend engineering", "api": "APIs",
    "frontend": "frontend", "devops-cloud": "DevOps and cloud", "analytics": "analytics", "testing": "software testing",
    "payments": "payments", "trading": "trading and investing", "healthcare": "healthcare", "education": "education",
    "energy-mobility": "energy and mobility", "security-compliance": "security and compliance", "crm-marketing": "CRM and marketing",
}
DOMAIN_CONCEPTS = {
    "AI/ML": {"ml", "nlp", "llm"},
    "Developer Tools": {"api", "testing", "devops-cloud", "backend"},
    "FinTech": {"payments", "trading"},
    "HealthTech": {"healthcare"},
    "EdTech": {"education"},
    "ClimateTech": {"energy-mobility"},
    "SaaS": {"crm-marketing", "analytics"},
    "Enterprise Tech": {"analytics", "security-compliance", "crm-marketing"},
}
_PATTERNS = {
    c: re.compile(r"(?<![a-z0-9+#.])(?:" + "|".join(re.escape(k) for k in sorted(kws, key=len, reverse=True)) + r")(?![a-z0-9+#])")
    for c, kws in CONCEPTS.items()
}

CITY_ALIASES = {
    "bangalore": "bengaluru", "bengaluru": "bengaluru", "bombay": "mumbai", "madras": "chennai",
    "gurugram": "delhi ncr", "gurgaon": "delhi ncr", "noida": "delhi ncr", "new delhi": "delhi ncr", "delhi": "delhi ncr", "ncr": "delhi ncr", "delhi ncr": "delhi ncr",
}
GENERIC_INSTITUTION_WORDS = {
    "university", "institute", "college", "of", "the", "and", "technology", "technological", "engineering", "school", "science", "sciences",
    "iit", "nit", "iiit", "bits", "indian", "national", "b", "tech", "btech", "be", "bachelor", "master", "phd", "ms", "in", "alumnus", "computer",
    "electrical", "electronics", "information", "artificial", "intelligence", "management", "business", "department", "dept",
}


def concepts_in(text: str) -> set[str]:
    t = (text or "").lower()
    return {c for c, p in _PATTERNS.items() if p.search(t)}


def city_key(location: str) -> str:
    t = re.sub(r"[^a-z ]", " ", (location or "").lower())
    t = " ".join(t.split())
    for alias in sorted(CITY_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{alias}\b", t):
            return CITY_ALIASES[alias]
    return t


def _inst_tokens(text: str) -> set[str]:
    t = re.sub(r"indian institute of technology", "iit", (text or "").lower())
    t = re.sub(r"national institute of technology", "nit", t)
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in GENERIC_INSTITUTION_WORDS and len(w) > 1}


def shares_institution(user_institutions: list[str], founder_education: list[str]) -> str | None:
    for u in user_institutions:
        ut = _inst_tokens(u)
        if not ut:
            continue
        for fe in founder_education:
            if ut & _inst_tokens(fe):
                return fe
    return None


def _entry_text(e: dict) -> str:
    return f"{e.get('title', '')} {e.get('details', '')}"


def _label(cs) -> str:
    return ", ".join(CONCEPT_LABELS.get(c, c) for c in sorted(cs))


def score_match(profile: dict, founder: dict, startup: dict) -> dict:
    """profile/founder/startup are plain dicts. Returns the full explanation."""
    tags = set(startup.get("tags") or [])
    startup_concepts = tags | DOMAIN_CONCEPTS.get(startup.get("domain", ""), set())
    comps: dict[str, dict] = {}
    missing: list[str] = []
    reasons: list[tuple[float, str]] = []

    def comp(key, score, detail, matched=()):
        comps[key] = {"key": key, "label": LABELS[key], "weight": WEIGHTS[key], "available": score is not None,
                      "score": None if score is None else round(score * 100), "detail": detail, "matched": list(matched)}

    # 1. technical skills
    skills = profile.get("skills") or []
    if not skills:
        comp("skills", None, "Add skills to your profile to score this.")
        missing.append("Your profile has no skills.")
    elif not startup_concepts:
        comp("skills", None, "No focus areas recorded for this startup.")
        missing.append("No technical focus areas recorded for this startup.")
    else:
        hit_skills = [s for s in skills if concepts_in(s) & startup_concepts]
        overlap = set().union(*[concepts_in(s) for s in skills]) & startup_concepts
        s = min(1.0, len(overlap) / SKILL_FULL_MARKS)
        detail = f"{', '.join(hit_skills[:6])} map to {_label(overlap)}." if overlap else "None of your skills map to this startup's focus areas."
        comp("skills", s, detail, hit_skills)
        if overlap:
            reasons.append((WEIGHTS["skills"] * s, f"Your skills ({', '.join(hit_skills[:3])}) map to {_label(overlap)}"))

    # 2. education and experience
    parts, notes, matched_exp = [], [], []
    user_inst = [e.get("institution", "") for e in profile.get("education") or [] if e.get("institution")]
    if profile.get("college"):
        user_inst.append(profile["college"])
    if user_inst and founder.get("education"):
        shared = shares_institution(user_inst, founder["education"])
        parts.append(1.0 if shared else 0.0)
        notes.append(f"Shared institution: {shared}." if shared else "No shared institution with this founder.")
        if shared:
            reasons.append((WEIGHTS["education_experience"] * 0.5, f"You share an institution with this founder ({shared})"))
    elif user_inst:
        missing.append("This founder's education isn't recorded, so alumni overlap can't be checked.")
    exp_entries = profile.get("experience") or []
    if exp_entries and startup_concepts:
        c = set().union(*[concepts_in(_entry_text(e)) for e in exp_entries]) & startup_concepts
        parts.append(min(1.0, len(c) / EXPERIENCE_FULL_MARKS))
        notes.append(f"Your experience touches {_label(c)}." if c else "Your listed experience doesn't touch this startup's focus areas.")
        matched_exp = sorted(c)
        if c:
            reasons.append((WEIGHTS["education_experience"] * min(1.0, len(c) / EXPERIENCE_FULL_MARKS), f"Your experience relates to {_label(c)}"))
    elif not exp_entries:
        missing.append("Your profile has no experience entries.")
    if parts:
        comp("education_experience", sum(parts) / len(parts), " ".join(notes), matched_exp)
    else:
        comp("education_experience", None, "Not enough data on either side to score this.")

    # 3. domain
    prefs = profile.get("preferred_domains") or []
    if not prefs:
        comp("domain", None, "Pick preferred startup domains to score this.")
        missing.append("You haven't chosen preferred startup domains.")
    else:
        ok = startup.get("domain") in prefs
        comp("domain", 1.0 if ok else 0.0, f"{startup.get('domain')} is {'one of' if ok else 'not among'} your preferred domains.", [startup.get("domain")] if ok else [])
        if ok:
            reasons.append((WEIGHTS["domain"], f"{startup.get('domain')} is one of your preferred domains"))

    # 4. projects
    projects = profile.get("projects") or []
    if not projects:
        comp("projects", None, "Add projects to your profile to score this.")
        missing.append("Your profile has no projects.")
    elif not startup_concepts:
        comp("projects", None, "No focus areas recorded for this startup.")
    else:
        relevant = []
        for p in projects:
            c = concepts_in(_entry_text(p)) & startup_concepts
            if c:
                relevant.append({"title": p.get("title", "Untitled project"), "matched": sorted(c)})
        all_c = set().union(*[set(r["matched"]) for r in relevant]) if relevant else set()
        s = min(1.0, len(all_c) / PROJECT_FULL_MARKS)
        detail = (f"{len(relevant)} project(s) relate to {_label(all_c)}." if relevant else "None of your projects touch this startup's focus areas.")
        comp("projects", s, detail, [r["title"] for r in relevant])
        comps["projects"]["relevant_projects"] = relevant
        if relevant:
            reasons.append((WEIGHTS["projects"] * s, f"Your project \"{relevant[0]['title'][:60]}\" relates to {_label(set(relevant[0]['matched']))}"))

    # 5. location
    locs = profile.get("preferred_locations") or []
    if not locs:
        comp("location", None, "Pick preferred locations to score this.")
        missing.append("You haven't chosen preferred locations.")
    elif not startup.get("location"):
        comp("location", None, "This startup's location isn't recorded.")
        missing.append("This startup's location isn't recorded.")
    else:
        ok = city_key(startup["location"]) in {city_key(l) for l in locs}
        comp("location", 1.0 if ok else 0.0, f"Based in {startup['location']}, {'one of' if ok else 'not among'} your preferred locations.", [startup["location"]] if ok else [])
        if ok:
            reasons.append((WEIGHTS["location"], f"Based in {startup['location']}, one of your preferred locations"))

    available = [c for c in comps.values() if c["available"]]
    total_w = sum(c["weight"] for c in available)
    score = round(sum(c["weight"] * c["score"] for c in available) / total_w) if total_w else None
    ordered = [WEIGHTS_KEY for WEIGHTS_KEY in WEIGHTS]
    return {
        "score": score,
        "coverage": round(100 * total_w / sum(WEIGHTS.values())),
        "components": [comps[k] for k in ordered],
        "reasons": [r for _, r in sorted(reasons, key=lambda x: -x[0])],
        "missing": list(dict.fromkeys(missing)),
        "relevant_projects": comps.get("projects", {}).get("relevant_projects", []),
        "overlapping_skills": comps["skills"]["matched"] if comps["skills"]["available"] else [],
    }


def similarity(a: dict, b: dict) -> tuple[int, list[str]]:
    """Startup-to-startup similarity for 'find similar founders'. Deterministic: domain, shared focus areas, location."""
    ca = set(a.get("tags") or []) | DOMAIN_CONCEPTS.get(a.get("domain", ""), set())
    cb = set(b.get("tags") or []) | DOMAIN_CONCEPTS.get(b.get("domain", ""), set())
    why, score = [], 0.0
    if a.get("domain") == b.get("domain"):
        score += 0.5
        why.append(f"Same domain: {a['domain']}")
    shared = ca & cb
    if shared:
        score += 0.4 * len(shared) / len(ca | cb)
        why.append(f"Shared focus: {_label(shared)}")
    if a.get("location") and city_key(a["location"]) == city_key(b.get("location", "")):
        score += 0.1
        why.append(f"Both in {a['location']}")
    return round(score * 100), why
