# ResumeAI

ResumeAI is a privacy-conscious resume analysis and job-description comparison dashboard built with Python and Streamlit. It helps students, fresh graduates, and job seekers review resume structure, see recognizable skills, compare wording against a role, and consider practical next steps.

> **Important:** ResumeAI provides coaching, not hiring decisions. Its quality score is a transparent application-generated heuristic—not an official ATS score and not a prediction of interviews, selection, or hiring. Review every suggestion and only include claims that are accurate.

## Features

- Upload resumes in PDF or DOCX format with file-type, signature, size, page-count, and archive-size checks.
- Extract selectable PDF text and DOCX paragraphs/tables in memory. Scanned PDFs may need OCR; OCR is not included.
- Show common resume headings, email/phone/link completeness signals, and explicitly labeled candidate names.
- Detect skills from a finite, inspectable built-in taxonomy.
- Explain the heuristic score category by category.
- Compare resume and job description with TF-IDF and cosine similarity; highlight matching and missing recognized skills and useful text terms.
- Suggest evidence-based resume improvements and learning/project ideas without telling users to claim skills they do not have.
- Create an in-memory PDF report that omits candidate name and raw resume text.
- Optionally call an OpenAI-compatible HTTPS endpoint after an explicit per-request consent, with common contact details redacted first. Rule-based analysis works without an API key.
- No application database, user accounts, permanent uploaded-file storage, OCR, or external LLM request by default.

## Technology

- Python 3.10+
- Streamlit for the dashboard
- spaCy for bounded tokenization and text-processing setup (no language model or cloud NLP is required)
- scikit-learn TF-IDF and cosine similarity
- PyMuPDF and python-docx for local document text extraction
- Plotly and Pandas for interactive score visualizations
- pytest for automated tests

## Install

PowerShell on Windows:

```powershell
cd "C:\path\to\ResumeAI"
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The Python launcher version can be adjusted to a supported Python 3.10-or-later installation. Run the application:

```powershell
python -m streamlit run app.py
```

Open the local address displayed by Streamlit. Streamlit upload size is capped at 5 MB in `.streamlit/config.toml`; PDF page count, extracted text, DOCX archive member count, and uncompressed archive size have additional limits.

## Application workflow

1. Use the sidebar to upload a PDF or DOCX resume.
2. Read the Overview heuristic score and point breakdown.
3. Use Resume insights to review detected sections and skills.
4. Optionally paste a job description in Job match. Resume and job text comparisons happen locally.
5. Review the rule-based suggestions and optional learning ideas.
6. Optionally export a report. The generated PDF is held in memory until downloaded.
7. Clear session data from the sidebar, or close the session. A new upload clears prior analysis.

## Optional AI suggestions

Rule-based suggestions are always available and do not require a key. To configure an OpenAI-compatible API, set environment variables **outside source control**:

```powershell
$env:OPENAI_API_KEY = "your-key"
$env:OPENAI_MODEL = "gpt-4o-mini"
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"
python -m streamlit run app.py
```

The provider is contacted only after the user checks an explicit consent box and presses the AI suggestions button. Before sending, the app removes obvious email addresses, phone numbers, profile links, and explicitly labeled candidate-name lines from up to 12,000 resume characters. This redaction is imperfect: identifying information can remain, and the pasted job description is also sent. Review the content and provider privacy terms before consenting. Requests require HTTPS and have a timeout. Provider failures leave local suggestions available.

`.env.example` documents the variables but is not automatically loaded. Do not commit credentials.

## Heuristic scoring

The score is calculated from available points in these transparent categories:

| Category | Maximum |
| --- | ---: |
| Contact details | 10 |
| Skills section | 15 |
| Education | 15 |
| Experience | 20 |
| Projects | 15 |
| Certifications | 5 |
| Structure and approximate length | 10 |
| Recognized job-skill coverage, when a job description is provided | 10 |

Earned points are divided by the available points and normalized to 0–100. A missing section reduces the score; it is not evidence that a person lacks that qualification. Dates, bullets, headings, skills, and links use simple text heuristics and are not independently verified. An application-generated score cannot represent an employer’s ATS, recruiter, or hiring criteria.

## Privacy and safety

- Uploaded bytes and extracted text are processed in the current Streamlit session; the app does not intentionally write them to disk, log resume contents, or store them in a database.
- Streamlit’s session and hosting infrastructure still handle the in-memory upload. For sensitive resumes, use a trusted private/local deployment and understand the hosting provider’s retention and logging practices.
- PDF signatures, file extension, page limits, and ZIP container structure are validated. Uploaded documents are read for text only; embedded content and macros are never executed. Macro-enabled Word archives are rejected.
- DOCX ZIP entries are checked against member-count and uncompressed-size limits to reduce archive expansion risk.
- Scanned PDFs are not OCR-processed or externally uploaded.
- A PDF export omits the candidate name and raw resume text, but may include recognized skill names and analysis derived from the resume.
- Optional AI is off by default. Consent sends a partially redacted resume excerpt and job description to the configured external provider; removing common identifiers cannot guarantee anonymity.
- The app does not score protected characteristics or automatically accept/reject candidates.

## Limitations

- Skill detection relies on a limited, transparent list of exact phrases and aliases. It may miss equivalent wording, context, proficiency, or specialist skills.
- Candidate name extraction intentionally reports only a name explicitly labeled “Name” or “Candidate name”; it does not guess.
- Section recognition works best with conventional headings. Complex columns, charts, scanned pages, and unusual document layouts may extract in an unexpected order.
- TF-IDF cosine similarity measures text overlap, not qualification, semantic fit, selection odds, or hiring outcomes.
- Optional provider suggestions can still be incorrect; check them against the original resume and verified experience.
- OCR, user authentication, resume storage, payment, and recruiter workflows are outside the current project.

## Tests and checks

```powershell
python -m pytest -q
python -m streamlit run app.py
```

Tests create synthetic PDF and DOCX documents in memory. Coverage includes accepted and invalid uploads, scan warnings, DOCX content, size limits, extraction, skill boundaries, section detection, job similarity and skill gaps, scoring, consent/redaction behavior, and PDF report privacy.

## Project layout

```text
ResumeAI/
├── app.py
├── config/
├── components/
├── services/
├── tests/
├── assets/
├── .streamlit/config.toml
└── requirements.txt
```

## Future improvements

- Optional local OCR with an explicit privacy notice.
- Broader, localized skill taxonomies with user-editable synonyms.
- More robust, layout-aware heading extraction.
- Accessibility and browser-based end-to-end testing.
- Optional local model support and opt-in user-managed report history.

## PythonVerse multi-agent workspace

The app workspace selector also opens PythonVerse's multi-agent learning workspace. It includes a dedicated
Multi-Agent Dashboard, an Agent Studio, and persisted interaction and handoff history. The ResumeAI workspace
remains available from the same selector.

The PythonVerse orchestration layer is a real LangGraph workflow, not a set of canned chatbot replies. A
provider-backed router selects one to three specialists; each specialist is a separate tool-enabled graph
with its own system instructions and assigned tools. The available specialists are Python Tutor, Code
Reviewer, Debugging, Quiz Generator, Learning Path, Coding Challenge, Project Mentor, and Progress Tracking.
The Agent Studio also offers explicit multi-agent handoffs such as Debug → Review.

### Configure PythonVerse

1. Install the project requirements with `python -m pip install -r requirements.txt`.
2. Create a MySQL database and a least-privilege application user. The app creates its four tables on first use.
3. Configure the following environment variables in the server environment before starting Streamlit:

   ```powershell
   $env:OPENAI_API_KEY = "your-server-side-key"
   $env:OPENAI_MODEL = "gpt-4o-mini"
   $env:OPENAI_BASE_URL = "https://api.openai.com/v1"
   $env:MYSQL_HOST = "localhost"
   $env:MYSQL_PORT = "3306"
   $env:MYSQL_DATABASE = "pythonverse"
   $env:MYSQL_USER = "pythonverse_app"
   $env:MYSQL_PASSWORD = "your-database-password"
   # For remote MySQL, also set MYSQL_SSL_CA to the trusted CA certificate path.
   python -m streamlit run app.py
   ```

   `.env.example` lists the variable names but is not loaded automatically. Never put API credentials in
   frontend code or commit them to source control. The provider endpoint must use HTTPS.
4. Choose PythonVerse in the workspace selector, then use Agent Studio. Requests are not sent until the
   learner checks the data-use consent box and submits a task.

Agent requests, responses, routing decisions, task states, and specialist-to-specialist handoffs are stored
in MySQL. Learner progress is keyed to an anonymous Streamlit session ID; this project does not implement
account authentication or a cross-device profile. The dashboard reports missing configuration or database
connection errors rather than substituting simulated agent responses. Python code supplied to reviewer and
debugger tools is syntax-inspected only; arbitrary learner code is never executed by the agent backend.

Run the focused agent tests with:

```powershell
python -m pytest tests/test_pythonverse_agents.py -q
```
#   M e d i C o m m a n d - A I  
 