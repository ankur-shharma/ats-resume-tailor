---
name: ats-resume-tailor
description: Universal 1-page ATS resume tailoring skill for any candidate and tech stack. Onboards a candidate's baseline profile once, extracts full untruncated job descriptions from any ATS/careers URL, enforces 100% Tier-1 prominent JD skills inside Technical Skills + >=80% overall JD skill coverage (bridging learnable skills with a prioritized 1-week interview ramp-up checklist while keeping biographical/employer history 100% BGV-true), auto-calibrates 95-97% 1-page PDFs via headless Chrome/Edge/Chromium across Windows/macOS/Linux, and enforces a mandatory 4-gate SHA-256 adversarial audit lock.
---

# ATS Resume Tailor — Tiered `>= 80%` JD Skill Coverage + 4-Gate Audit Lock

Activate this skill whenever the user shares **one or more job posting URLs or job descriptions** and asks for **tailored resumes**, when called by `job-radar`, or when setting up / updating a candidate profile.

> [!IMPORTANT]
> **Core Architecture (Maximum ATS Shortlist Rate + BGV-Safe Employment Truth):**
> 1. **Two-Zone Smart ATS Skill Strategy (`100%` Tier-1 + `>= 80%` Overall JD Skill Coverage)**:
>    - **Zone 1 — Locked Biographical & Employment History (BGV-Safe)**: Employer names, client names, job titles, employment dates, degrees, graduation year, and real work/project accomplishments in `Experience` & `Projects` MUST remain truthful to `<SKILL_ROOT>/profile/candidate_profile.md` (never invent fake employers, fake past projects, or claim past employer production migrations that never happened).
>    - **Zone 2 — Tiered Learnable ATS Skill Bridging (`Technical Skills` & `Summary`)**: Modern ATS screens filter resumes heavily on skill keywords, and adjacent software/cloud/AI tools can be ramped up in ~1 week once an interview is scheduled:
>      - **Tier 1 (Core / Prominent / Must-Have JD Skills)**: Skills in the Job Title, in `Required / Must-Have / Minimum / Priority Qualifications`, or mentioned `>= 2` times in the core JD body → **`100%` of Tier-1 skills MUST appear specifically inside the `Technical Skills` section** (front-loaded at the start of their category rows!).
>      - **Tier 2 (Secondary / Preferred / Good-to-Have JD Skills)**: Supporting ecosystem tools or preferred-section items → Pick the most prominent Tier-2 skills so **overall JD skill coverage (`Tier 1 + Tier 2`) is strictly `>= 80%`** (target `85–95%`).
>      - **1-Week Interview Ramp-Up Checklist**: Every newly bridged skill added beyond the candidate's baseline profile MUST be surfaced to the candidate as a prioritized **1-Week Interview Prep Plan** (Tier-1 bridged skills first, Tier-2 second).
> 2. **True Structural Tailoring**: Reorder lead bullets inside each role so Bullet #1 and Bullet #2 hit the JD's primary mission immediately, order `Projects` by track relevance, and align the `Headline` & `Summary` to the target role family.
> 3. **Mandatory 4-Gate Independent Adversarial Audit Lock**: Every resume MUST pass both deterministic `jd_skill_coverage.py` / `lint_resume_spec.py` checks AND a fresh, zero-context auditor across all 4 gates before `publish_resumes.py` unlocks final delivery.

---

## Resolving `<SKILL_ROOT>`

- If this `SKILL.md` sits at the repository root (e.g. `.agents/skills/ats-resume-tailor/SKILL.md`), `<SKILL_ROOT>` is this directory.
- If loaded as an Antigravity Plugin (`~/.gemini/config/plugins/ats-resume-tailor/skills/ats-resume-tailor/SKILL.md`), `<SKILL_ROOT>` is two levels up (`~/.gemini/config/plugins/ats-resume-tailor`).

### Key Scripts (`<SKILL_ROOT>/scripts/`)
- `init_profile.py` — First-run onboarding check & base PDF text extractor.
- `fetch_jds.py` — Cross-platform Universal Full-JD Extractor (Greenhouse, Lever, Ashby, Workday, Oracle Cloud HCM, Eightfold, Amazon, Apple, Google, JSON-LD, headless Chromium fallback).
- `jd_skill_coverage.py` — Deterministic Tier-1 (`100%` in `Technical Skills`) + Tier-2 (`>= 80%` overall) JD skill extractor, coverage verifier, and 1-week ramp-up detector.
- `lint_resume_spec.py` — Pre-render Biographical Scope, Tiered `>= 80%` ATS Skill Coverage, Technical-Sanity, Grammar & Single-Line Layout Linter.
- `render_resume_pdf.py` — Cross-platform 10-Step Max-Fill Auto-Calibrating 1-Page Chrome/Edge/Chromium PDF Renderer (`94–98%` vertical fill, zero bottom gap).
- `verify_pdf_fill.py` — Exact `pypdf` Y-coordinate 1-page & zero-bottom-gap verifier.
- `prepare_audit_packet.py` — Cryptographic SHA-256 4-Gate Audit Packet Builder (embeds `jd_skill_coverage` and hard-fails `< 80%` coverage or `< 100%` Tier-1 before audit).
- `publish_resumes.py` — Cryptographic SHA-256 Audit Lock + `>= 80%` ATS Coverage Lock + Local `output/` & Optional Private Google Drive Publisher.

---

## Step-by-Step Execution Workflow

### Step 0: Check Candidate Profile (Automatic First-Run Onboarding)
```bash
python "<SKILL_ROOT>/scripts/init_profile.py" --check
```
- **If `STATUS: READY`**: Read `<SKILL_ROOT>/profile/candidate_profile.md` and `<SKILL_ROOT>/profile/profile_rules.json` in full and proceed to **Step 1**.
- **If `STATUS: ONBOARDING_REQUIRED`**:
  1. Ask the user for their **existing base resume** (PDF/DOCX/text) and extract via `init_profile.py --extract-pdf` if PDF.
  2. Ask 3 quick onboarding questions:
     - *Are there any completely non-target domains/tools (e.g., hardware VLSI/RTOS, SAP ABAP, unbuilt project names) you want hard-excluded even if a JD mentions them?*
     - *Which tools should never be claimed inside past employer work bullets (`work_experience_excluded_tools`)?*
     - *Save verified PDFs locally (`output/`), or also upload privately to a Google Drive Folder ID?*
  3. Write `<SKILL_ROOT>/profile/candidate_profile.md` and `<SKILL_ROOT>/profile/profile_rules.json` (with `"min_jd_skill_coverage": 80.0` and `"require_100pct_tier1_in_skills": true`).

---

### Step 1: Extract Full Untruncated JDs & Extract Tier-1 / Tier-2 Skills
1. Fetch the complete untruncated JD text for every requested URL:
   ```bash
   python "<SKILL_ROOT>/scripts/fetch_jds.py" \
     --out "<SKILL_ROOT>/data/fetched_jds_<tag>.json" \
     "<url_1>" "<url_2>"
   ```
2. Read **every** extracted JD completely (never guess from URL slugs; never bypass CAPTCHAs).
3. For each viable JD, extract its explicit **`tier1Skills`** and **`tier2Skills`**:
   - **`tier1Skills` (Prominent / Must-Have — `100%` MANDATORY in `Technical Skills`)**: Every core language, framework, database, cloud/CI tool, or engineering practice in the Job Title, `Minimum / Required / Must-Have / Priority Qualifications`, or emphasized `2+` times in core responsibilities. *(Note: When a JD writes an explicit OR-choice like `"Angular, React, or Vue"`, record `"React / Angular / Vue"` and feature the candidate's strongest matching choice — or both if emphasized!)*
   - **`tier2Skills` (Secondary / Preferred)**: Supporting tools in `Preferred / Good-to-Have / Bonus` sections.

---

### Step 2: Craft Spec JSONs (`100%` Tier-1 in `Technical Skills` + `>= 80%` Total JD Skills)
For each role, write `<SKILL_ROOT>/specs/<slug>.json`:
1. **Role-Aligned Headline (`<= 6` words)** & **Crisp 2-Sentence Human Senior-Engineer Summary (`38–55` words, `<= 5` bolded spans)**:
   - Lead directly with the role title and years of experience (`Software Engineer with over 1 year of experience building...` — do **not** open with `"20XX ... graduate"` when the candidate already has full-time SWE experience).
   - Sentence 1 highlights 2–3 verified systems/pillars matching the JD's primary mission; Sentence 2 states supporting verified & bridged technical stack proficiency (`Skilled in...` / `Proficient in...`), never claiming bridged ramp-up tools were deployed at a past employer.
   - **Strict Anti-Keyword-Salad Rules**: Never parrot generic HR clauses (*"analyzing software requirements, implementing features"*, *"enhancing and maintaining critical software components"*), never write tautologies (*"Software Engineer with experience in software development"*), never dump 8+ comma-separated tools into Summary prose (put the full keyword matrix in `Technical Skills`!), and **reserve `**bold**` strictly for concrete technologies, architectures, and quantified metrics** (`<= 5` bold spans in Summary, `<= 4` per bullet — never bold soft verbs/nouns like `**debugging**`, `**code reviews**`, `**technical documentation**`, or `**0-1**`).
2. **Dynamic Bullet Ordering in `Experience` & `Projects` (100% BGV-True & Un-Stuffed)**:
   - Keep employers, dates, canonical project facts, and real metrics truthful to `candidate_profile.md`, reordering bullets inside each role so Bullet #1 and Bullet #2 target the JD's top responsibilities immediately, and placing the most relevant verified project first. Never inject awkward JD buzzwords (`"critical software components"`, `"0-1"`, `"information security"`) into verified employer bullets.
3. **Front-Loaded, Single-Line `Technical Skills` (`100%` Tier-1 + Top Tier-2 -> `>= 80%` JD Coverage)**:
   - Place **`100%` of `tier1Skills`** inside `Technical Skills`, ordered **left-to-right so Tier-1 skills sit FIRST** in each category row! (When a corporate boilerplate JD omits explicit tool lists, include the mandatory domain-archetype core stack — e.g., `C, C++, Python, Linux, Operating Systems, Data Structures & Algorithms` for embedded/platform SW.)
   - Include prominent `tier2Skills` so overall JD skill coverage (`Tier 1 + Tier 2`) reaches **`>= 80%` (aim for `85–95%`)**.
   - Keep every `Category: items` row `<= 115` chars (`<= 118` hard max) so every row renders on **1 single line** with zero single-word orphan wraps (use `5` or `6` crisp skill categories if needed rather than cramming a 130-char row).
   - Keep `Technical Skills` strictly technical — never put soft-skill/process filler (`Code Reviews`, `Technical Documentation`, `Problem Solving`), never group relational SQL DBs (`PostgreSQL, MySQL`) under `NoSQL`, and never put prose metrics (`100M+ rows`) or `"Exploring:"` qualifiers inside `Technical Skills`.

---

### Step 3: Deterministic Linter (`>= 80%` Coverage Check), 1-Page PDF Render & Visual Check
1. Lint the spec **against the extracted JD** (enforces `100%` Tier-1 in `Technical Skills` + `>= 80%` overall JD skill coverage + scope & line-length checks):
   ```bash
   python "<SKILL_ROOT>/scripts/lint_resume_spec.py" \
     --track <track> \
     --jd-file "<SKILL_ROOT>/data/fetched_jds_<tag>.json" \
     --jd-index <0-based-index> \
     "<SKILL_ROOT>/specs/<slug>.json"
   ```
2. Render the 1-page 95–97% full-fill PDF:
   ```bash
   python "<SKILL_ROOT>/scripts/render_resume_pdf.py" \
     --spec "<SKILL_ROOT>/specs/<slug>.json" \
     --out "<SKILL_ROOT>/tailored_resumes/<Candidate>_<Company>_<Role>.pdf"
   ```
3. Visually inspect every rendered PDF via `read_file` to confirm strictly 1 page, `95–97%` vertical fill, single-line Project headers, and single-line `Technical Skills` rows.

---

### Step 4: MANDATORY 4-Gate Independent Adversarial Audit
1. Write `<SKILL_ROOT>/data/tailor_manifest_<tag>.json` (including `tier1Skills`, `tier2Skills`, `competencyMap`, `eligibilityNotes`, full `jdText`, and optional URL-free `referralDM`) and build the SHA-256 packet:
   ```bash
   python "<SKILL_ROOT>/scripts/prepare_audit_packet.py" \
     --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" \
     --out "<SKILL_ROOT>/data/tailor_audit_packet_<tag>.json"
   ```
   *(Note: `prepare_audit_packet.py` automatically runs `jd_skill_coverage.py` and aborts immediately if any item has `< 100%` Tier-1 skills in `Technical Skills` or `< 80%` overall JD skill coverage!)*
2. Spawn a **fresh, zero-context independent auditor** (`swarm` worker pinned to `required_auditor_model` such as `gemini-4-carbon-high` in Antigravity, or isolated subagent in other harnesses — **never `fork`**) to audit all **4 Gates** and write `<SKILL_ROOT>/data/tailor_audit_report_<tag>.json`:
   - **Gate 1 — Biographical & Employer Truthfulness**: Verify employer names, dates, degrees, project facts, and `referralDM` attribution against `candidate_profile.md` & `profile_rules.json` (**Important**: Learnable Tier-1/Tier-2 JD skills bridged into `Technical Skills` and `Summary` proficiency to satisfy the `>= 80%` ATS requirement ARE explicitly authorized — only fail Gate 1 if fake past employers/dates are invented, if bridged skills are falsely fabricated as past employer `Experience` bullets, or if a `blocked_patterns` hard exclusion is violated!).
   - **Gate 2 — Tiered `>= 80%` ATS Skill Coverage, Domain Stack Common-Sense & Structural Tailoring (`tailoring_score >= 85`)**: Verify against full `jdText` (including `Department` / `Business Unit`) that **`100%` of prominent Tier-1 JD skills appear in `Technical Skills`** (front-loaded), **overall JD skill coverage is `>= 80%`**, lead bullets inside each role prioritize the JD's core responsibilities, and `eligibilityNotes` lists the **1-Week Interview Prep Plan** for any bridged skills alongside any YOE/location alerts. **Boilerplate JD Rule**: Never rubber-stamp a corporate boilerplate JD (`<= 3` extracted tools)! Ask what core languages/tools a real hiring manager on that team expects (e.g., `C` and `C++` + `Linux` + `Python` for Qualcomm Platform/Embedded SW) and HARD FAIL if missing!
   - **Gate 3 — Senior-Engineer Summary Quality, Anti-Keyword-Salad & Technical Sanity**: Read the 2-sentence `Summary` out loud as a senior hiring manager. **HARD FAIL** if `Summary` contains tautologies (*"Software Engineer with experience in software development"*), verbatim JD-clause parroting (*"analyzing software requirements, implementing features"*, *"enhancing and maintaining critical software components"*), comma-dumped laundry lists of 8+ tools/soft-skills repeating `Technical Skills`, visual over-bolding (`> 6` bolded spans in Summary or bolding generic words like `**debugging**`, `**code reviews**`), or leading with `"20XX ... graduate"` when the candidate already has full-time SWE experience. Also fail misgrouped skill categories, relational-under-NoSQL errors, or broken grammar.
   - **Gate 4 — Visual 1-Page PDF Inspection (`read_file` on EVERY PDF)**: Strictly 1 page, ~95–97% vertical fill, zero bottom gap, single-line Project headers, and single-line `Technical Skills` rows with zero orphan wraps.

---

### Step 5: Cryptographic Audit-Locked Publication & 1-Week Prep Delivery
```bash
python "<SKILL_ROOT>/scripts/publish_resumes.py" \
  --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" \
  --audit-report "<SKILL_ROOT>/data/tailor_audit_report_<tag>.json" \
  --out "<SKILL_ROOT>/data/published_resumes_<tag>.json"
```
In your reply to the user, present for every role:
1. Verified PDF link(s)
2. **ATS JD Skill Coverage (`%`) & Tier-1 Coverage (`100%`)**
3. **Prioritized 1-Week Interview Prep Checklist** (listing any bridged Tier-1 & Tier-2 skills added for ATS shortlisting so the candidate knows exactly what to study when an interview is scheduled).
