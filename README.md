# ATS Resume Tailor — Tiered `>= 80%` JD Skill Coverage + 1-Page Chromium PDF + 4-Gate Cryptographic Audit Lock

An agentic **Skill & Antigravity Plugin** that turns any job posting URL (or batch of URLs) into **high-shortlist-rate, BGV-safe, 1-page ATS PDF resumes** calibrated to **95–97% vertical fill** — deterministically guaranteeing **`100%` of Tier-1 prominent JD skills inside `Technical Skills`** and **`>= 80%` overall JD skill coverage** alongside a **prioritized 1-Week Interview Prep Checklist** for any bridged skills.

Works out of the box on **Windows, macOS, and Linux** across **Google Antigravity** (both as a first-class Plugin and as a `.agents/skills/` workspace skill), **Claude Code**, **Cursor**, and **Codex**.

---

## Why This Exists

Resume tailoring has to solve **two real-world constraints at once**:
1. **Passing the Automated ATS Keyword Filter (`>= 80%` Skill Match)**: If a JD filters on `Java, Spring Boot, Microservices, PostgreSQL, Redis, Apache Kafka, Docker, AWS` and your resume omits `Redis` and `Kafka` even though you can ramp up on both in a week before the technical round, the ATS drops your resume before a human ever sees it.
2. **Surviving Background Verification (BGV) & Deep Work-History Grilling**: Blindly inventing fake employers, fake dates, or claiming *"Led a 10-node Kafka migration at Employer X"* destroys credibility in interviews and BGV.

**`ats-resume-tailor` v1.1** uses a **Two-Zone Smart ATS Architecture**:
- **Zone 1 (Immutable Employment & Biographical Ground Truth)**: Employers, titles, dates, degrees, and real work/project accomplishments stay 100% truthful to your gitignored `profile/candidate_profile.md`.
- **Zone 2 (Tiered `>= 80%` ATS Skill Bridging + 1-Week Prep Plan)**:
  - **Tier-1 Prominent JD Skills** (Job Title, Must-Have / Minimum Qualifications, or repeated `>= 2x` in core responsibilities) → **`100%` mandatory inside `Technical Skills`** (front-loaded at the start of each category row).
  - **Tier-2 Secondary / Preferred JD Skills** → Top prominent skills included so **total JD skill coverage (`Tier 1 + Tier 2`) is strictly `>= 80%`**.
  - **Prioritized 1-Week Interview Ramp-Up Output**: `jd_skill_coverage.py` automatically diffs the tailored resume against your baseline profile and outputs the exact bridged skills (Tier-1 priority first) to study once an interview is scheduled.

```mermaid
flowchart LR
  A["Job URLs / JDs"] --> B["fetch_jds.py\nFull Untruncated JD API/DOM"]
  B --> T["jd_skill_coverage.py\nTier-1 (Must-Have) vs\nTier-2 (Preferred) Split"]
  P["profile/ (Gitignored)\ncandidate_profile.md +\nprofile_rules.json"] --> C["BGV-Safe Bullets +\nFront-Loaded Technical Skills"]
  T --> C
  C --> D["lint_resume_spec.py\n100% Tier-1 in Skills +\n>=80% Overall JD Match"]
  D --> E["render_resume_pdf.py\n10-Step Auto-Calibrating\n1-Page Chromium PDF (95-97%)"]
  E --> F["prepare_audit_packet.py\nSHA-256 + Coverage Lock"]
  F --> G["Independent Zero-Context\n4-Gate Adversarial Auditor"]
  G -->|"PASS"| H["publish_resumes.py\nVerified PDF + 1-Week\nInterview Prep Checklist"]
```

---

## Requirements

- **Python 3.10+** (`pip install -r requirements.txt` — only `requests` and `pypdf`)
- **Any Chromium-based browser** (**Google Chrome**, **Chromium**, **Microsoft Edge**, or **Brave** — auto-detected across Windows, macOS, and Linux, or set `CHROME_BIN=/path/to/chrome`)
- *(Optional)* Antigravity `gdrive` CLI for private Google Drive uploads in addition to local `output/` PDFs.

---

## Installation

### Option A — Global Antigravity Plugin
```bash
git clone https://github.com/ankur-shharma/ats-resume-tailor.git ~/.gemini/config/plugins/ats-resume-tailor
python -m pip install -r ~/.gemini/config/plugins/ats-resume-tailor/requirements.txt
```

### Option B — Standalone Workspace Skill (Antigravity, Claude Code, Cursor, Codex)
```bash
git clone https://github.com/ankur-shharma/ats-resume-tailor.git .agents/skills/ats-resume-tailor
python -m pip install -r .agents/skills/ats-resume-tailor/requirements.txt
```

---

## Quick Smoke Test

```bash
python scripts/lint_resume_spec.py \
  --profile-rules examples/sample_profile_rules.json \
  examples/sample_resume_spec.json

python scripts/render_resume_pdf.py \
  --spec examples/sample_resume_spec.json \
  --out output/Alex_Rivera_Sample_Resume.pdf
```

---

## License

MIT © [Ankur Sharma](https://github.com/ankur-shharma)
