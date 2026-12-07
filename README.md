# ATS Resume Tailor — Zero-Fabrication 1-Page Resume Pipeline + 4-Gate Cryptographic Audit Lock

An agentic **Skill & Antigravity Plugin** that turns any job posting URL (or batch of URLs) into **genuinely tailored, zero-hallucination, 1-page ATS PDF resumes** calibrated to **95–97% vertical fill** — enforced by a deterministic pre-flight linter and a **cryptographic SHA-256 4-Gate independent adversarial audit lock**.

Works out of the box on **Windows, macOS, and Linux** across **Google Antigravity** (both as a first-class Plugin and as a `.agents/skills/` workspace skill), **Claude Code**, **Cursor**, and **Codex**.

---

## Why This Exists

Most AI resume tailors fail in three predictable ways:
1. **Silent Hallucinations**: Inventing tools from the JD (`Kubernetes`, `Angular`, `Kafka`) that the candidate cannot defend in an interview.
2. **Lazy 3-Word Keyword Swaps**: Keeping the exact same bullet order for a Frontend role, a Backend Distributed Systems role, and a Cloud/DevOps role while stuffing keywords into the summary.
3. **Broken 1.3-Page or Half-Empty PDFs**: Spilling 4 lines onto Page 2, leaving a 30% blank gap at the bottom of Page 1, or wrapping single orphan words in `Technical Skills`.

**`ats-resume-tailor`** solves all three with deterministic engineering guardrails:

```mermaid
flowchart LR
  A["Job URLs / JDs"] --> B["fetch_jds.py\nFull Untruncated JD API/DOM"]
  P["profile/ (Gitignored)\ncandidate_profile.md +\nprofile_rules.json"] --> C["Competency Map &\nDynamic Bullet Priority"]
  B --> C
  C --> D["lint_resume_spec.py\nZero-Fabrication &\nTechnical Sanity Linter"]
  D --> E["render_resume_pdf.py\n10-Step Auto-Calibrating\n1-Page Chromium PDF (95-97%)"]
  E --> F["prepare_audit_packet.py\nSHA-256 Manifest + PDF Hash"]
  F --> G["Independent Zero-Context\n4-Gate Adversarial Auditor"]
  G -->|"verdict == PASS &\nscore >= 85"| H["publish_resumes.py\nVerified output/ PDF +\nOptional Private Drive Upload"]
  G -->|"FAIL"| C
```

---

## Key Features

- **Zero-PII Git Architecture**: Your personal ground truth lives strictly inside gitignored `profile/candidate_profile.md` and `profile/profile_rules.json`. If missing on first run, the skill interviews you from your existing base resume PDF/text in under 60 seconds.
- **Universal Full-JD Extractor (`scripts/fetch_jds.py`)**: Pulls complete, untruncated job descriptions directly from **Greenhouse, Lever, Ashby, Workday CXS, Oracle Cloud HCM (`ShortDescriptionStr`), Eightfold AI, Amazon.jobs, Apple Careers, Google Careers, JSON-LD `JobPosting`**, and client-rendered SPAs via cross-platform headless Chrome/Edge/Chromium `--dump-dom`.
- **Honest Upfront Triage**: Automatically flags closed/404 requisitions, foreign relocation alerts, non-software domain mismatches, or YOE stretch gaps before you burn a referral slot.
- **Profile-Driven Deterministic Linter (`scripts/lint_resume_spec.py`)**:
  - Blocks any candidate-specified unverified skill/project (`blocked_patterns`) and prevents hobby/personal-only tools (`work_experience_excluded_tools`) from leaking into employer work bullets.
  - Catches senior-engineer red flags automatically (e.g., grouping relational SQL DBs like `PostgreSQL`/`MySQL` under `NoSQL`, decimal `1.4 YOE` jargon, prose metrics inside `Technical Skills`, single-asterisk markdown typos, and `Technical Skills` rows > `118` chars that cause orphan wraps).
  - Supports one-off `--expected-name` and `--expected-email` overrides for special referral portals without modifying your global profile.
- **10-Step Max-Fill Auto-Calibrating PDF Renderer (`scripts/render_resume_pdf.py` + `scripts/verify_pdf_fill.py`)**: Steps down a 10-rung typography ladder via headless Chrome/Edge/Chromium and checks exact `pypdf` text baseline Y-coordinates (`min_y <= 58pt`) so every PDF is **strictly 1 page** at **94–98% vertical fill** (`Letter` or `A4`).
- **Cryptographic SHA-256 4-Gate Audit Lock (`scripts/prepare_audit_packet.py` + `scripts/publish_resumes.py`)**: Refuses to publish unless an independent zero-context auditor verifies the exact `manifest_sha256` and `pdf_sha256` across:
  1. **Gate 1**: Zero-Fabrication & Scope Attribution
  2. **Gate 2**: True JD Tailoring & Lead-Bullet Priority (`tailoring_score >= 85/100`)
  3. **Gate 3**: Senior-Engineer Technical & Grammar Sanity
  4. **Gate 4**: Visual 1-Page Layout Inspection (zero bottom gap, zero single-word orphan wraps)

---

## Requirements

- **Python 3.10+** (`pip install -r requirements.txt` — only `requests` and `pypdf`)
- **Any Chromium-based browser** installed on your system (**Google Chrome**, **Chromium**, **Microsoft Edge**, or **Brave** — auto-detected on Windows, macOS, and Linux, or set `CHROME_BIN=/path/to/chrome`)
- *(Optional)* Antigravity `gdrive` CLI if you want automatic private Google Drive folder uploads in addition to local `output/` PDFs.

---

## Installation

### Option A — Install as an Antigravity Plugin (Global across all workspaces)
```bash
git clone https://github.com/ankur-shharma/ats-resume-tailor.git ~/.gemini/config/plugins/ats-resume-tailor
python -m pip install -r ~/.gemini/config/plugins/ats-resume-tailor/requirements.txt
```

### Option B — Install as a Standalone Workspace Skill (Antigravity, Claude Code, Cursor, Codex)
```bash
# Workspace-scoped skill:
git clone https://github.com/ankur-shharma/ats-resume-tailor.git .agents/skills/ats-resume-tailor
python -m pip install -r .agents/skills/ats-resume-tailor/requirements.txt
```
*(For Claude Code global skills, clone into `~/.claude/skills/ats-resume-tailor`.)*

---

## Quick Smoke Test (Using the Included Fictional Sample Profile)

You can test the full linter + 1-page auto-calibrating PDF renderer immediately after cloning without entering any personal data:

```bash
python scripts/lint_resume_spec.py \
  --profile-rules examples/sample_profile_rules.json \
  examples/sample_resume_spec.json

python scripts/render_resume_pdf.py \
  --spec examples/sample_resume_spec.json \
  --out output/Alex_Rivera_Sample_Resume.pdf
```

---

## How First-Time Onboarding Works

1. Start a chat with your AI agent and say:
   > *"Set up my candidate profile for `ats-resume-tailor` using `/path/to/my_current_resume.pdf`"* (or simply paste a job URL directly — the skill automatically detects first run!).
2. The skill extracts your verified Experience, Projects, Skills, and Education, asks you which unverified tools to **strictly block**, and writes two gitignored files locally:
   - `profile/candidate_profile.md` — Your canonical single source of truth.
   - `profile/profile_rules.json` — Your deterministic zero-fabrication & delivery rules.
3. From then on, simply paste **1 or 15 job posting URLs** and ask:
   > *"Give me tailored resumes for these links"*

---

## License

MIT © [Ankur Sharma](https://github.com/ankur-shharma)
