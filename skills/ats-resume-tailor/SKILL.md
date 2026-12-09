---
name: ats-resume-tailor
description: Universal 1-page ATS resume tailoring skill for any candidate and tech stack. Onboards a candidate's baseline profile once, extracts full untruncated job descriptions from any ATS/careers URL, enforces 100% Tier-1 prominent JD skills inside Technical Skills + >=80% overall JD skill coverage (bridging learnable skills with a prioritized 1-week interview ramp-up checklist while keeping biographical/employer history 100% BGV-true), auto-calibrates 95-97% 1-page PDFs via headless Chrome/Edge/Chromium across Windows/macOS/Linux, and enforces a mandatory 4-gate SHA-256 adversarial audit lock.
---

# ATS Resume Tailor — Tiered `>= 80%` JD Skill Coverage + 4-Gate Audit Lock

When installed as an Antigravity Plugin (`~/.gemini/config/plugins/ats-resume-tailor/skills/ats-resume-tailor/SKILL.md`), `<SKILL_ROOT>` is two directories up (`~/.gemini/config/plugins/ats-resume-tailor`). Always read `<SKILL_ROOT>/SKILL.md` for full details and execute Steps 0–5 below:

1. **Step 0 — Candidate Onboarding Check**:
   ```bash
   python "<SKILL_ROOT>/scripts/init_profile.py" --check
   ```
2. **Step 1 — Universal Full-JD Extraction & Tier-1 / Tier-2 Skill Classification**:
   ```bash
   python "<SKILL_ROOT>/scripts/fetch_jds.py" --out "<SKILL_ROOT>/data/fetched_jds_<tag>.json" "<url_1>" "<url_2>"
   ```
   Classify JD skills into **Tier 1 (Must-Have / Title / Repeated `>=2x` — `100%` mandatory in `Technical Skills`)** and **Tier 2 (Preferred / Secondary — pick prominent ones so `Tier 1 + Tier 2 >= 80%`)**. Keep `Experience` & `Projects` 100% BGV-true while bridging learnable Tier-1/Tier-2 JD skills cleanly into `Technical Skills` (front-loaded) and `Summary` proficiency.
3. **Step 2 & 3 — Lint (`100%` Tier-1 + `>= 80%` Overall JD Coverage), Render 1-Page PDF & Visually Inspect**:
   ```bash
   python "<SKILL_ROOT>/scripts/lint_resume_spec.py" --track <track> --jd-file "<SKILL_ROOT>/data/fetched_jds_<tag>.json" --jd-index <idx> "<SKILL_ROOT>/specs/<slug>.json"
   python "<SKILL_ROOT>/scripts/render_resume_pdf.py" --spec "<SKILL_ROOT>/specs/<slug>.json" --out "<SKILL_ROOT>/tailored_resumes/<Name>_<Company>_<Role>.pdf"
   ```
4. **Step 4 — SHA-256 Audit Packet + Fresh 4-Gate Adversarial Auditor**:
   ```bash
   python "<SKILL_ROOT>/scripts/prepare_audit_packet.py" --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" --out "<SKILL_ROOT>/data/tailor_audit_packet_<tag>.json"
   ```
   Spawn a fresh zero-context auditor (`swarm` worker or isolated subagent) to verify Biographical/Employer Truth, `100%` Tier-1 in `Technical Skills` + `>= 80%` JD Skill Coverage (`tailoring_score >= 85`), Senior-Engineer Technical Sanity, and 1-Page Visual Fill (`read_file`).
5. **Step 5 — Audit-Locked Delivery + 1-Week Interview Prep Plan**:
   ```bash
   python "<SKILL_ROOT>/scripts/publish_resumes.py" --manifest "<SKILL_ROOT>/data/tailor_manifest_<tag>.json" --audit-report "<SKILL_ROOT>/data/tailor_audit_report_<tag>.json" --out "<SKILL_ROOT>/data/published_resumes_<tag>.json"
   ```
