# ScholarMate AI

![Python](https://img.shields.io/badge/Python-3.11%2B-0F2744?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-0D9488?logo=fastapi&logoColor=white)
![Vertex AI Ready](https://img.shields.io/badge/Vertex%20AI-Prepared%20(ADC)-1D3C63?logo=googlecloud&logoColor=white)
![AI Mode](https://img.shields.io/badge/Default%20AI%20Mode-Mock%20AI-F59E0B)
![DevFest Pakistan 2026](https://img.shields.io/badge/DevFest%20Pakistan%202026-Agents%20of%20Change-0D9488)

**ScholarMate AI** is an AI-powered scholarship discovery, deterministic eligibility verification, and application drafting assistant built for Pakistani students for the **DevFest Pakistan 2026 Buildathon — Agents of Change**.

> **Important Transparency Notice:**
> - By default, this repository runs in **Mock AI mode** (`SCHOLARMATE_AI_MODE=mock`) so anyone can test the full workflow locally without Google Cloud credentials.
> - All records currently in `data/scholarships.json` are **clearly labelled demonstration records** (`is_demo: true`, `SAMPLE / DEMO RECORD`) intended for MVP testing—students should always verify official scholarship portals before applying.
> - This application runs locally and is **not deployed** to production.

---

## Problem Statement

Pakistani students—from Intermediate (HSSC/FSc/ICS) through Undergraduate, Master's, and PhD programs—face major barriers when searching for scholarships:

- **Fragmented Information:** Opportunities are scattered across university notices, provincial endowment portals, and national programs with inconsistent formatting.
- **Ambiguous Eligibility:** Students often waste time preparing applications for scholarships whose CGPA, percentage, city, degree, or financial-need criteria they do not meet.
- **Unhelpful Guesswork:** Purely generative chatbots can hallucinate scholarship programs or assume missing student details instead of asking clarifying questions.
- **Application Friction & Privacy Risks:** First-time applicants struggle to organize required documents and draft strong personal statements, while unverified forms sometimes ask for sensitive personal data like CNIC numbers.

---

## Our Solution

**ScholarMate AI** separates **deterministic verification** from **generative explanation**:

1. A curated JSON dataset (`data/scholarships.json`) holds structured, clearly labelled demo scholarship records with explicit source metadata.
2. A pure Python **Eligibility Engine** (`backend/eligibility.py`) evaluates student profiles against each scholarship's rules without guessing—explicitly asking follow-up questions when required profile fields are missing.
3. A **Gemini Service Layer** (`backend/gemini_service.py`)—supporting **Mock AI mode** out of the box and prepared for **Google Cloud Vertex AI** (`google-genai` SDK via backend ADC)—explains prioritized matches, generates tailored checklists, and drafts editable personal statements.
4. A **Privacy-First Web UI** (`frontend/`) persists the student's non-sensitive profile in browser `localStorage` and **never collects CNIC numbers, passwords, or bank/financial account details**.

---

## Key Features

- **Student Profile Management (`My Profile`)**
  - Captures Full Name, optional Email, Education Level, Degree/Program, University/College, CGPA or Percentage Marks, City, Scholarship Interests, Financial Need readiness, and Academic/Career Goal.
  - Includes **Edit Profile** / **Save Profile** controls, inline form validation, a live **Profile Completion** percentage bar, a **Profile Summary Card**, sample profile loader, and `localStorage` persistence (`scholarmate_student_profile_v1`).
- **Scholarship Finder (`Find Scholarships`)**
  - Searches and filters the curated dataset (`data/scholarships.json`) by keyword and category (`merit`, `need`, `stem`, `research`).
  - Displays scholarship name, provider, deadline, award/eligibility summary, source link, and explicit `SAMPLE / DEMO` badges.
- **Eligibility Checker (`backend/eligibility.py`)**
  - Evaluates education level (normalizing aliases like `FSc`, `HSSC`, `BS`, `MS`, `MPhil`, `PhD`), degree/program, CGPA/marks percentage, city, and financial-need readiness.
  - Returns `eligible`, `needs_info`, or `not_eligible`, a deterministic score (`0–100`), met/unmet requirements, and follow-up questions for missing information.
- **Personalized Recommendations (`Dashboard`)**
  - Greets the student by saved name, displays Profile Completion %, counts of Matching and Eligible scholarships, the top 3 recommended scholarships, and quick links to **Find Scholarships**, **Application Assistant**, and **My Profile**.
- **Application Assistant (`Application Assistant`)**
  - Launches directly from any scholarship card or via the top navigation scholarship selector.
  - Generates an editable **Personal Statement Draft** with live word count, copy-to-clipboard, and `.txt` download support.
- **Application Checklist**
  - Produces a tailored preparation checklist from each scholarship's required documents, missing-profile reminders, and portal verification guidance with interactive completion checkboxes (`X of Y steps completed`).

---

## How the AI Agent Works (Workflow)

```text
Student Profile (Browser localStorage)
        │
        ▼
POST /api/match  ──►  1. Dataset Search Tool (backend/scholarship_store.py)
        │                    └─ Filters curated demo records in data/scholarships.json
        ▼
                      2. Deterministic Eligibility Engine (backend/eligibility.py)
                             └─ Verifies rules, computes score, lists missing_fields & questions
        │
        ▼
                      3. Gemini Service Layer (backend/gemini_service.py)
                             ├─ SCHOLARMATE_AI_MODE=mock   ──► Local grounded Mock AI output
                             └─ SCHOLARMATE_AI_MODE=vertex ──► Vertex AI Gemini (ADC)
                                                               (falls back safely to mock_fallback if ADC missing)
        │
        ▼
Structured JSON Response (Priority Rank, Eligibility Breakdown, AI Explanation, Source Info)
```

For `POST /api/assistant`, the backend runs the same deterministic eligibility check on the selected `scholarship_id` and passes only grounded profile + scholarship context to `gemini_service.generate_application_assistant(...)` to produce the checklist and editable personal statement.

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend API** | Python 3.11+, FastAPI, Uvicorn | REST API & static frontend serving |
| **Validation & Config** | Pydantic v2, `python-dotenv` | Request/response schemas & `.env` loading |
| **AI Integration** | `google-genai` SDK + Local Mock AI | Prepared for Google Cloud Vertex AI (`vertexai=True`) |
| **Dataset** | Curated JSON (`data/scholarships.json`) | 6 clearly labelled demonstration scholarship records |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (`localStorage`) | Responsive SaaS UI, SVG logo, client-side profile storage |
| **Testing** | Pytest | Unit tests for deterministic eligibility & demo labels |

---

## Project Architecture & Folder Structure

```text
ScholarMate-AI/
├── .env.example                 # Environment configuration template (safe placeholders)
├── .gitignore                   # Excludes .env, .venv/, __pycache__/, credentials, caches
├── README.md                    # Project documentation
├── requirements.txt             # Python dependencies
├── backend/
│   ├── __init__.py
│   ├── config.py                # Loads SCHOLARMATE_AI_MODE, GCP_PROJECT_ID, GCP_LOCATION, GEMINI_MODEL
│   ├── models.py                # Pydantic schemas (StudentProfile, EligibilityResult, Match/Assistant I/O)
│   ├── scholarship_store.py     # Deterministic dataset loader & keyword/attribute search tool
│   ├── eligibility.py           # Deterministic eligibility & missing-field question engine
│   ├── gemini_service.py        # Mock AI mode + Google Cloud Vertex AI Gemini integration
│   └── main.py                  # FastAPI routes (/api/health, /api/scholarships, /api/match, /api/assistant)
├── data/
│   └── scholarships.json        # 6 clearly labelled demo scholarship records
├── frontend/
│   ├── index.html               # Multi-view SPA (Dashboard, Find Scholarships, My Profile, Assistant)
│   ├── styles.css               # Navy blue, teal & white responsive SaaS styling
│   └── app.js                   # View routing, localStorage profile persistence, validation & API calls
└── tests/
    └── test_eligibility.py      # Deterministic eligibility and dataset verification unit tests
```

---

## Installation & Setup (Windows PowerShell)

1. **Clone the repository:**
   ```powershell
   git clone https://github.com/huzaifa-devpk/ScholarMate-AI.git
   cd ScholarMate-AI
   ```

2. **Create and activate a Python virtual environment (Python 3.11+):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Create your local `.env` file from `.env.example`:**
   ```powershell
   Copy-Item .env.example .env
   ```

---

## Running the FastAPI Backend

Start the local development server from the project root:

```powershell
.\.venv\Scripts\uvicorn.exe backend.main:app --reload
```

Then open **`http://127.0.0.1:8000`** in your browser.

---

## Environment Variable Configuration

Configuration lives in `.env` (never committed; copied from `.env.example`):

```env
# Local testing mode: "mock" (no GCP auth needed) or "vertex" (uses Vertex AI via ADC)
SCHOLARMATE_AI_MODE=mock

# Google Cloud Vertex AI settings (backend-only)
GCP_PROJECT_ID=devfest-buildathon-516515
GCP_LOCATION=us-central1
GEMINI_MODEL=gemini-2.5-flash
```

- Keep `SCHOLARMATE_AI_MODE=mock` for local testing without Google Cloud credentials.
- All GCP settings remain strictly on the backend; no credentials are ever exposed in `frontend/`.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the ScholarMate AI web application (`frontend/index.html`). |
| `GET` | `/api/health` | Returns service health, active `ai_mode`, `gcp_project_id`, and loaded scholarship count. |
| `GET` | `/api/scholarships` | Searches curated demo scholarships with optional `q`, `scholarship_type`, and `education_level` query parameters. |
| `POST` | `/api/match` | Runs deterministic dataset search + eligibility evaluation, then ranks and explains matches via Mock AI or Vertex AI. |
| `POST` | `/api/assistant` | Generates a personalized application checklist and editable personal statement draft for a selected `scholarship_id`. |

---

## Testing Instructions

Run the unit test suite with Pytest from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

`tests/test_eligibility.py` currently verifies:
- All records in `data/scholarships.json` are labelled as demo entries with source metadata (`test_dataset_records_are_labelled_demo_with_sources`).
- Eligible undergraduate STEM profile matching (`test_eligible_undergrad_stem_student`).
- Missing profile fields trigger follow-up questions instead of assumptions (`test_missing_profile_fields_prompt_instead_of_assuming`).
- City and CGPA mismatches mark applications as `not_eligible` (`test_city_and_cgpa_mismatch_marks_not_eligible`).

---

## Screenshots

*Placeholders below—capture screenshots from `http://127.0.0.1:8000` before final submission:*

- **Dashboard View:** `[Placeholder: docs/screenshots/dashboard.png — Personalized greeting, profile completion %, KPIs, and top recommended scholarships]`
- **Find Scholarships View:** `[Placeholder: docs/screenshots/find-scholarships.png — Category/keyword filters, deterministic eligibility breakdown, and DEMO badges]`
- **My Profile View:** `[Placeholder: docs/screenshots/my-profile.png — Profile Summary Card, completion bar, Edit/Save controls, and validation]`
- **Application Assistant View:** `[Placeholder: docs/screenshots/application-assistant.png — Interactive checklist and editable personal statement draft]`
 <img width="1920" height="852" alt="5" src="https://github.com/user-attachments/assets/abbab58c-26f5-46db-b7a2-90a8a44af9d2" />
 
<img width="1906" height="832" alt="6" src="https://github.com/user-attachments/assets/5f309336-4593-47fb-a3d6-8f12bbb23ee8" />



---

## Google Cloud & Gemini Integration Status

- **Current Default Status:** The application currently runs in **Mock AI mode** (`SCHOLARMATE_AI_MODE=mock`) for safe, zero-cost local execution and testing.
- **Vertex AI Readiness:** `backend/gemini_service.py` is configured to use the official `google-genai` SDK with `genai.Client(vertexai=True, project=settings.gcp_project_id, location=settings.gcp_location)` targeting project `devfest-buildathon-516515`, location `us-central1`, and model `gemini-2.5-flash` via **Application Default Credentials (ADC)**.
- **Safe Fallback:** If `SCHOLARMATE_AI_MODE=vertex` is set before local ADC (`gcloud auth application-default login`) is configured, `backend/gemini_service.py` catches the authentication error and safely falls back to `mock_fallback` with a clear UI notice.
- **Deployment Status:** Local MVP only (not deployed to Cloud Run or Agent Engine yet).

---

## Future Improvements

- Replace demonstration records in `data/scholarships.json` with verified, regularly updated Pakistani university, HEC, and provincial scholarship feeds.
- Complete local Google Cloud CLI / ADC setup and switch `SCHOLARMATE_AI_MODE=vertex` for live Gemini explanations and drafting.
- Add bilingual English and Urdu guidance support for students across Pakistan.
- Add exportable PDF application packets and deadline calendar reminders.
- Deploy the backend container safely to Google Cloud Run when ready for public testing.

---

## DevFest Pakistan 2026 Buildathon — Agents of Change

Built for **DevFest Pakistan 2026 Buildathon — Agents of Change** to help Pakistani students discover relevant scholarships transparently, understand eligibility without guesswork, and prepare stronger applications safely.

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
