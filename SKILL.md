---
name: ats-resume-tailor
description: Universal zero-fabrication 1-page ATS resume tailoring skill for any candidate and tech stack. Onboards a candidate's verified ground-truth profile once, extracts full untruncated job descriptions from any ATS/careers URL, maps JD competencies to real evidence, dynamically reorders bullets and role-pure skills, auto-calibrates 95-97% full-page 1-page PDFs via headless Chrome/Edge/Chromium across Windows/macOS/Linux, and enforces a mandatory 4-gate independent adversarial audit lock (SHA-256 verified) before publishing local PDFs or private Google Drive uploads.
---

# ATS Resume Tailor — Zero-Fabrication JD Alignment + 4-Gate Audit Lock

Activate this skill whenever the user shares **one or more job posting URLs or job descriptions** and asks for **tailored resumes**, or asks to **set up / update their candidate resume profile**.

> [!IMPORTANT]
> **Core Engineering Principles (Zero Hallucinations & Zero Cosmetic Keyword Swaps):**
> 1. **Zero Fabrication**: 100% of facts, metrics, dates, employers, projects, degrees, and tools MUST come strictly from `<SKILL_ROOT>/profile/candidate_profile.md` and pass `<SKILL_ROOT>/profile/profile_rules.json` (gitignored so user PII is never committed).
> 2. **True Structural Tailoring**: Every resume MUST begin from a **JD Competency Map** — aligning the headline to the target role family, reordering lead bullets inside each role to hit the JD's #1 and #2 responsibilities first, ordering Projects by track relevance, and curating role-pure single-line `Technical Skills` rows.
> 3. **Mandatory 4-Gate Independent Adversarial Audit Lock**: **NEVER** deliver an unaudited PDF or upload directly via `gdrive`. Every resume MUST pass a fresh, zero-context auditor across all 4 gates (*Zero-Fabrication*, *True JD Tailoring >= 85/100*, *Senior-Engineer Technical Sanity*, and *Visual 1-Page Layout*) and pass `publish_resumes.py`'s SHA-256 verification lock.
> 4. **Privacy by Default**: Final verified PDFs are saved locally to `<SKILL_ROOT>/output/`. If optional Google Drive upload is configured in `profile_rules.json`, files are uploaded privately to that folder — **NEVER** run public `anyone` link sharing on resumes.

---

## Resolving `<SKILL_ROOT>`

- If this `SKILL.md` sits at the repository root (e.g. `.agents/skills/ats-resume-tailor/SKILL.md`), `<SKILL_ROOT>` is this directory.
- If loaded as an Antigravity Plugin (`~/.gemini/config/plugins/ats-resume-tailor/skills/ats-resume-tailor/SKILL.md`), `<SKILL_ROOT>` is two levels up (`~/.gemini/config/plugins/ats-resume-tailor`).
- Python dependencies (`requests`, `pypdf`) can live in `<SKILL_ROOT>/.venv` or system Python 3.10+.

### Directory Layout
- `<SKILL_ROOT>/profile/candidate_profile.md` *(gitignored)* — Canonical verified ground truth for the user.
- `<SKILL_ROOT>/profile/profile_rules.json` *(gitignored)* — Deterministic linter & publisher config (`expected_name`, `expected_email`, `blocked_patterns`, `work_experience_excluded_tools`, `delivery`).
- `<SKILL_ROOT>/examples/` — Sanitized fictional templates (`sample_candidate_profile.md`, `sample_profile_rules.json`, `sample_resume_spec.json`).
- `<SKILL_ROOT>/scripts/init_profile.py` — First-run onboarding check & base PDF text extractor.
- `<SKILL_ROOT>/scripts/fetch_jds.py` — Cross-platform Universal Full-JD Extractor (Greenhouse, Lever, Ashby, Workday, Oracle Cloud HCM, Eightfold, Amazon, Apple, Google, JSON-LD, headless Chromium fallback).
- `<SKILL_ROOT>/scripts/lint_resume_spec.py` — Profile-driven Zero-Fabrication, Technical-Sanity, Grammar & Line-Length Linter.
- `<SKILL_ROOT>/scripts/render_resume_pdf.py` — Cross-platform 10-Step Max-Fill Auto-Calibrating 1-Page Chrome/Edge/Chromium PDF Renderer (`94–98%` vertical fill, zero bottom gap).
- `<SKILL_ROOT>/scripts/verify_pdf_fill.py` — Exact `pypdf` Y-coordinate 1-page & zero-bottom-gap verifier.
- `<SKILL_ROOT>/scripts/prepare_audit_packet.py` — Cryptographic SHA-256 4-Gate Audit Packet Builder.
- `<SKILL_ROOT>/scripts/publish_resumes.py` — Cryptographic SHA-256 Audit Lock + Local `output/` & Optional Private Google Drive Publisher.

---

## Step-by-Step Execution Workflow

### Step 0: Check Candidate Profile (Automatic First-Run Onboarding)
Before tailoring any resume, run:
```bash
python "<SKILL_ROOT>/scripts/init_profile.py" --check
```
- **If `STATUS: READY`**: Read `<SKILL_ROOT>/profile/candidate_profile.md` and `<SKILL_ROOT>/profile/profile_rules.json` in full and proceed to **Step 1**.
- **If `STATUS: ONBOARDING_REQUIRED`**:
  1. Ask the user to share their **existing base resume** (PDF path, pasted text, or Markdown) plus any extra verified projects/metrics not yet on their old resume.
  2. If they provide a PDF, extract its exact text via:
     ```bash
     python "<SKILL_ROOT>/scripts/init_profile.py" --extract-pdf "<path/to/resume.pdf>"
     ```
  3. Ask **3 quick onboarding questions** (do not guess!):
     - *Are there any unverified, outdated, or half-built skills/projects you want strictly **blocked** so the AI never includes them?*
     - *Are any tools (e.g., `Claude Code`, `GitHub Copilot`, hobby frameworks) used **only on personal projects** and never to be claimed inside employer work bullets?*
     - *Do you want verified PDFs saved **locally only** (`output/`), or also uploaded privately to a specific **Google Drive Folder ID**?*
  4. Write `<SKILL_ROOT>/profile/candidate_profile.md` and `<SKILL_ROOT>/profile/profile_rules.json` modeled on `<SKILL_ROOT>/examples/sample_candidate_profile.md` and `<SKILL_ROOT>/examples/sample_profile_rules.json`, then re-run `init_profile.py --check` to confirm `STATUS: READY`.

---

### Step 1: Extract Full Untruncated JDs & Triage Honestly
1. Fetch the complete untruncated JD text for every requested URL:
   ```bash
   python "<SKILL_ROOT>/scripts/fetch_jds.py" \
     --out "<SKILL_ROOT>/data/fetched_jds_<tag>.json" \
     "<url_1>" "<url_2>"
   ```
2. Read **every** extracted JD in `fetched_jds_<tag>.json` completely. Never guess requirements from a URL slug. (If a target portal is gated by a CAPTCHA or anti-bot wall, **never** bypass it — report the block to the user and ask them to paste the JD text.)
3. **Honest Triage**:
   - **Closed / 404 / Expired Requisition**: Report clearly to the user and skip PDF generation.
   - **Hard Mismatch** (e.g., `8+ years` Staff/Principal role for a junior engineer, or non-software physical/hardware role): Flag clearly why applying may waste an application/referral slot.
   - **Stretch / Relocation Alert** (e.g., `2+ years` vs. `1.4 years`, foreign location, or missing 1 preferred framework): Build the strongest **100% honest** tailored resume (zero fabrication of missing tools!) AND disclose the stretch prominently in `eligibilityNotes` and in your user summary.

---

### Step 2: Build the JD Competency Map & Write Spec JSONs
For each target role, determine its primary track (`backend`, `java`, `fullstack`, `web`, `python`, `genai`, `data`, `devops`, etc.) and build a **3-to-6 point `competencyMap`** pairing each core JD requirement with verified evidence from `candidate_profile.md` BEFORE writing `<SKILL_ROOT>/specs/<slug>.json` (follow schema in `examples/sample_resume_spec.json`):

1. **Role-Aligned Headline (`<= 6` words, zero `|` or `—` keyword stuffing)**:
   - Match the target posting's genuine role family grounded in the candidate's real background (never invent a fake past title the candidate hasn't held).
2. **Sharp 2-Sentence Summary (Zero Technical Blunders)**:
   - Lead Sentence 1 with accurate experience tenure and the **top 3 verified technical pillars** matching this JD.
   - Use Sentence 2 for supporting verified databases, testing, architecture, or CI/CD practices.
   - **Technical Sanity**: Never group relational SQL databases (`PostgreSQL`, `MySQL`, `SQLite`) under `NoSQL databases (...)`; never claim skills-only languages as multi-year employer work projects if they don't appear in `Verified Work Experience`.
3. **Dynamic Bullet Ordering & Depth (Strict Reverse-Chronological Employer Dates)**:
   - Keep employers/roles in reverse-chronological order, **reordering bullets inside each role** so Bullet #1 and Bullet #2 hit the JD's primary mission immediately.
   - Expand verified architectural detail on JD-critical bullets and condense off-track bullets so total density lands cleanly on 1 full page.
4. **Track-Ordered Verified Projects**:
   - Order verified projects from `candidate_profile.md` so the project closest to the target JD sits **first**. Keep each project header (`name + stack + tag`) concise (`<= 102` chars) so it stays on 1 single line.
5. **Role-Pure, Single-Line `Technical Skills` (`4–6` categories, `<= 115` chars per row)**:
   - Order categories and tools left-to-right by JD priority; strip off-track clutter and prose metrics (`100M+ rows`, `Exploring:`). Every `Category: items` row MUST fit on **1 single line** in the rendered PDF with zero single-word orphan wraps.
   - *(Optional One-Off Referral Identity Override)*: If the user explicitly requests a specific referral email or full legal name for specific roles only, set `name`/`contact` on those specs and pass `--expected-name` / `--expected-email` without altering their global `profile/`.

---

### Step 3: Lint, Render 95–97% 1-Page PDFs, and Visually Inspect
1. Run the deterministic linter:
   ```bash
   python "<SKILL_ROOT>/scripts/lint_resume_spec.py" \
     --track <track> \
     "<SKILL_ROOT>/specs/<slug>.json"
   ```
2. Render the 1-page auto-calibrated PDF (`render_resume_pdf.py` steps through 10 presets and runs `verify_pdf_fill.py` automatically):
   ```bash
   python "<SKILL_ROOT>/scripts/render_resume_pdf.py" \
     --spec "<SKILL_ROOT>/specs/<slug>.json" \
     --out "<SKILL_ROOT>/tailored_resumes/<Candidate>_<Company>_<Role>.pdf"
   ```
3. **Visual Pre-Check**: Inspect every rendered PDF (e.g. via `read_file`) to confirm strictly 1 page, `94–98%` vertical fill (zero blank bottom gap), single-line Project headers, and single-line `Technical Skills` rows before invoking the auditor.

---

### Step 4: MANDATORY 4-Gate Independent Adversarial Audit
**NEVER skip this step — even for a single resume.**
1. Write `<SKILL_ROOT>/data/tailor_manifest_<tag>.json` containing an array of items (`slug`, `company`, `role`, `location`, `applyUrl`, `track`, `eligibilityNotes`, `competencyMap`, `specPath`, `pdfPath`, full untruncated `jdText`, optional URL-free `referralDM`, and optional one-off `expectedName` / `expectedEmail`).
2. Build the cryptographically hashed SHA-256 audit packet:
   ```bash
   python "<SKILL_ROOT>/scripts/prepare_audit_packet.py" \
     --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" \
     --out "<SKILL_ROOT>/data/tailor_audit_packet_<tag>.json"
   ```
3. Spawn a **fresh, zero-context independent auditor** (never fork your own conversation context!):
   - **In Antigravity**: Spawn a fresh `swarm` worker (`workspace: "inherit"`, pinned to `required_auditor_model` from `profile_rules.json` if set — e.g. `gemini-4-carbon-high` — or default model; remember to write `.system_generated/swarm/plan.json` per `swarm_pane` skill).
   - **In Other Agent Harnesses (Claude Code / Cursor / Codex)**: Invoke an isolated zero-context subagent.
4. Brief the auditor to read `candidate_profile.md`, `profile_rules.json`, and `tailor_audit_packet_<tag>.json`, visually inspect **every** PDF, enforce all **4 Adversarial Gates**, and write `<SKILL_ROOT>/data/tailor_audit_report_<tag>.json`:
   - **Gate 1 — Zero-Fabrication & Identity**: Cross-check every claim, metric, scope attribution, project, skill, and `referralDM` against `candidate_profile.md` & `profile_rules.json` (fail if standalone projects are misattributed to an employer in `referralDM` or if any blocked/personal-only tool leaks).
   - **Gate 2 — True JD Tailoring & Bullet Priority (`tailoring_score` 0–100, HARD FAIL if `< 85`)**: Verify against full `jdText` that headline, lead bullets in each role, project ordering, and `Technical Skills` genuinely target this JD, and `eligibilityNotes` candidly discloses any YOE/stack/location/domain gap.
   - **Gate 3 — Senior-Engineer Technical & Grammar Sanity**: Fail any technical phrasing blunder, misgrouped skill category, broken grammar, or unnatural JD-parroting.
   - **Gate 4 — Visual 1-Page PDF Inspection**: Strictly 1 page, ~95–97% balanced vertical fill, zero bottom gap, reverse-chronological dates, single-line Project headers, and single-line `Technical Skills` rows with zero orphan wraps.
   - Required JSON schema for `tailor_audit_report_<tag>.json`:
     ```json
     {
       "auditor_model": "<model-identifier>",
       "verdict": "PASS or FAIL",
       "manifest_sha256": "<exact manifest_sha256 from tailor_audit_packet>",
       "summary": "Overall adversarial audit summary",
       "items": [
         {
           "index": 1,
           "company": "...",
           "role": "...",
           "pdfPath": "...",
           "pdf_sha256": "<exact pdf_sha256 from tailor_audit_packet>",
           "tailoring_score": 93,
           "status": "PASS or FAIL",
           "findings": ["..."]
         }
       ]
     }
     ```
5. If **any** item fails or scores `< 85`, fix the spec/manifest, re-lint, re-render, rebuild `tailor_audit_packet_<tag>.json`, and re-audit until `verdict == "PASS"`. Cleanly terminate any swarm auditor worker once `PASS` is signed.

---

### Step 5: Cryptographic Audit-Locked Publication
Run `publish_resumes.py` (which cryptographically verifies `manifest_sha256`, every `pdf_sha256`, `verdict == "PASS"`, `tailoring_score >= 85`, 1-page count, identity, and blocked-skill rules before copying verified PDFs to `output/` and optionally uploading privately to Google Drive):
```bash
python "<SKILL_ROOT>/scripts/publish_resumes.py" \
  --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" \
  --audit-report "<SKILL_ROOT>/data/tailor_audit_report_<tag>.json" \
  --out "<SKILL_ROOT>/data/published_resumes_<tag>.json"
```
Present the verified PDF links, tailoring breakdown, and any candid stretch/location alerts clearly to the user.
