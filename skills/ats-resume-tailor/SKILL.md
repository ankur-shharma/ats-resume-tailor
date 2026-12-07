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

- When installed as an Antigravity Plugin (`~/.gemini/config/plugins/ats-resume-tailor/skills/ats-resume-tailor/SKILL.md`), `<SKILL_ROOT>` is two directories up (`~/.gemini/config/plugins/ats-resume-tailor`).
- When cloned directly into `.agents/skills/ats-resume-tailor/`, `<SKILL_ROOT>` is the folder containing `scripts/` and `examples/`.
- Always read and follow `<SKILL_ROOT>/SKILL.md` (which mirrors these exact Steps 0–5) using `<SKILL_ROOT>/scripts/*` and `<SKILL_ROOT>/profile/*`.

---

## Quick Command Reference (`<SKILL_ROOT>/scripts/`)

1. **Step 0 — Check / Onboard Candidate Profile**:
   ```bash
   python "<SKILL_ROOT>/scripts/init_profile.py" --check
   # If ONBOARDING_REQUIRED and user provides a base PDF resume:
   python "<SKILL_ROOT>/scripts/init_profile.py" --extract-pdf "<path/to/base_resume.pdf>"
   ```
   Ask the user for any blocked/unverified skills, personal-project-only tools, and local vs. private Google Drive output preference, then create `<SKILL_ROOT>/profile/candidate_profile.md` and `<SKILL_ROOT>/profile/profile_rules.json` modeled on `<SKILL_ROOT>/examples/`.

2. **Step 1 — Extract Full Untruncated JDs & Triage Honestly**:
   ```bash
   python "<SKILL_ROOT>/scripts/fetch_jds.py" --out "<SKILL_ROOT>/data/fetched_jds_<tag>.json" "<url_1>" "<url_2>"
   ```

3. **Step 2 & 3 — Map Competencies, Lint Spec JSON, Render 95–97% 1-Page PDF & Visually Inspect**:
   ```bash
   python "<SKILL_ROOT>/scripts/lint_resume_spec.py" --track <track> "<SKILL_ROOT>/specs/<slug>.json"
   python "<SKILL_ROOT>/scripts/render_resume_pdf.py" --spec "<SKILL_ROOT>/specs/<slug>.json" --out "<SKILL_ROOT>/tailored_resumes/<Name>_<Company>_<Role>.pdf"
   ```
   Visually inspect every rendered PDF via `read_file` to verify 1 page, ~95–97% vertical fill, zero bottom gap, and single-line `Technical Skills` rows.

4. **Step 4 — Cryptographic SHA-256 Packet + Fresh Independent 4-Gate Adversarial Audit**:
   ```bash
   python "<SKILL_ROOT>/scripts/prepare_audit_packet.py" --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" --out "<SKILL_ROOT>/data/tailor_audit_packet_<tag>.json"
   ```
   Spawn a fresh zero-context auditor (`swarm` worker or isolated subagent — never fork!) to verify **Gate 1 (Zero-Fabrication)**, **Gate 2 (True JD Tailoring >= 85/100)**, **Gate 3 (Senior-Engineer Technical & Grammar Sanity)**, and **Gate 4 (Visual 1-Page Layout via `read_file`)**, writing `<SKILL_ROOT>/data/tailor_audit_report_<tag>.json`.

5. **Step 5 — Audit-Locked Final Delivery**:
   ```bash
   python "<SKILL_ROOT>/scripts/publish_resumes.py" --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" --audit-report "<SKILL_ROOT>/data/tailor_audit_report_<tag>.json" --out "<SKILL_ROOT>/data/published_resumes_<tag>.json"
   ```
