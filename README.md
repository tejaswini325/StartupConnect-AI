# StartupConnect AI

**Cold email, done honestly.** Upload your resume, discover Indian startup founders who match your background, and write short emails built only from true facts about you and them.

Built for the Proofr Founding Full-Stack Tech Internship assignment. It is a demo: **no email ever reaches a founder.** Test emails go only to your own address, or are simulated.

---

## What it does

| Step | Feature |
| --- | --- |
| 1. Add your background | Upload a resume PDF (parsed with PyMuPDF) or fill the profile by hand. Every extracted field is editable, and the profile is saved in SQLite. |
| 2. Find the right people | A ranked list of founders with role, company, domain, location and the reasons each one fits you. |
| 3. Profile view | Founder and startup details, sources with links, and a score breakdown. |
| 4. Review and send | A short email built from your profile and the founder record, with the facts used shown beside it. Edit, regenerate, save drafts, preview, and send a **test** copy to yourself. |
| 5. Track outreach | Statuses, private notes, follow-up reminders and manually marked replies. |

Also included: domain-level email checks and a methodology document (see the submission links).

## Key design decisions

- **Explainable matching.** Score = weighted sum of five components (skills 25%, education and experience 20%, domain 25%, projects 20%, location 10%). Components with missing data are left out and the score is normalised over the rest, so missing information never counts as a match or a miss.
- **Honest data.** 31 startups and 63 founders. **4 startups (9 founders) are verified** against public sources with source URLs and check dates. The rest are real companies labelled **Unverified**, and emails for them mention only the company name and domain.
- **Fact-grounded emails.** Deterministic templates, with no AI model and no API keys. Every sentence comes from a stored fact, and the facts and their sources are listed next to the draft.
- **Safe by construction.** The backend rejects any recipient except the email saved in your profile, requires explicit confirmation to test-send, and labels simulated sends as simulated.
- **No founder emails stored or guessed.** Email discovery works at the domain level (live MX lookup, mail provider detection), and pattern templates are shown as non-evidence.

## Tech stack

- **Frontend:** React, Vite, TypeScript, Tailwind CSS, React Router, Recharts, Lucide icons
- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, SQLite (PostgreSQL-ready through `DATABASE_URL`)
- **Processing:** PyMuPDF (resume text), dnspython (domain checks)
- **Cost:** free. No paid APIs, no keys.

## Setup

**Requirements:** Python 3.10+ and Node.js 18+.

### 1. Backend

Windows (CMD):
```cmd
cd backend
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

macOS / Linux:
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

The database is created on first start and the founder dataset is seeded automatically (the seed is idempotent). Check http://localhost:8000/api/health, and see the API docs at http://localhost:8000/docs.

### 2. Frontend (second terminal)

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. The dev server proxies `/api` to the backend.

### 3. Tests (optional)

```bash
cd backend
pytest -q
```
38 tests cover seeding, search and filters, matching, email generation, recipient safety, test-send simulation, the tracker and migrations.

## Try the full flow

1. **My Profile:** upload a resume PDF, correct any field, add your email, objective, domains and locations, then save.
2. **Discover Founders:** search or filter, then open a **Verified** founder (Sarvam AI, Gnani.ai, Razorpay or Postman).
3. Press **Write email** and then **Generate email**. Edit it, **Save draft**, and **Send test email**. Without SMTP it is simulated and labelled so.
4. Try changing the recipient to another address. The backend rejects it.
5. **Outreach Tracker:** change the status, add a note, set a follow-up date, mark a reply, then check **Overview** for updated metrics.

## Configuration (`backend/.env`)

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Default `sqlite:///./startupconnect.db` |
| `CORS_ORIGINS` | Allowed frontend origins (default `http://localhost:5173`) |
| `MAX_UPLOAD_MB` | Resume size limit (default 5) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | **Optional.** If set, test emails are really sent, to your own address only. If blank, test sends are simulated. |

Never commit `backend/.env`; it is git-ignored. No credentials ever reach the frontend.

## Project structure

```
backend/
  app/
    api/          routes (profile, founders, email, outreach, overview)
    core/         config, database, migrations
    data/         curated startup dataset with sources
    models/       SQLAlchemy models
    schemas/      Pydantic schemas
    services/     resume parser, matching, email generator, mail safety, outreach, email discovery
    seed.py       idempotent seed script (python -m app.seed)
  scripts/        domain_report.py (real-sample domain check)
  tests/          pytest suite
frontend/
  src/            pages, components, layouts, hooks, services (API), types, utils
```

## API overview

- **Profile:** `GET|PUT /api/profile`, `POST /api/profile/resume`, `GET /api/profile/options`
- **Founders:** `GET /api/founders`, `/api/founders/filters`, `/api/founders/{id}`, `/{id}/similar`, `/{id}/email-discovery`
- **Saved:** `GET /api/saved`, `POST|DELETE /api/saved/{id}`
- **Email:** `GET /api/email/status`, `POST /api/email/generate`, `GET|POST /api/email/drafts`, `GET|PUT|DELETE /api/email/drafts/{id}`, `POST /api/email/test-send`
- **Outreach:** `GET /api/outreach`, `/api/outreach/summary`, `GET|PUT|DELETE /api/outreach/{id}`, `POST /api/outreach/{id}/status`, `/follow-up`, `/follow-up/complete`
- **Overview:** `GET /api/overview`

## Founder-email approach (real sample)

No founder email is stored. The method is a ladder of evidence: official-site published addresses, naming conventions proven by public examples, domain-level checks, and a permitted verification service. A real-sample run of the domain check over all 31 startups:

```bash
cd backend
python -m scripts.domain_report
```
It prints a table and writes `domain_report.csv`. It probes no mailbox and sends nothing. The cost model per 1,000 founders is in the methodology document.

## Limitations

- Only 4 of 31 startups are source-verified; the rest are labelled Unverified.
- Most listed startups are growth-stage, not early-stage.
- Resume parsing is rule-based and works on text PDFs only (no OCR for scanned files).
- Startup focus areas used for skill matching are inferred from product descriptions, so scores are conservative.
- Test sends are simulated unless SMTP is configured. The real SMTP path is tested only against a fake server.
- Not deployed. Run it locally with the steps above. SQLite data on ephemeral hosts resets on redeploy.

## Deployment notes

A backend `Dockerfile` and a frontend `vercel.json` are included. For the frontend set `VITE_API_URL` to the backend URL; for the backend set `CORS_ORIGINS` to the frontend URL. Use PostgreSQL through `DATABASE_URL` if you need persistence.
