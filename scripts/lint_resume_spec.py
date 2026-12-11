#!/usr/bin/env python3
"""
Profile-Driven Biographical Truth, Tiered >=80% ATS JD Skill Coverage, Technical-Sanity,
Grammar & Single-Line Layout Linter for ats-resume-tailor.

Enforces BEFORE any PDF is rendered:
  1. Header identity check (`expected_name` + `expected_email`, with one-off referral CLI overrides)
  2. Candidate-configured hard exclusions (`blocked_patterns`) & work-bullet scope boundaries
     (`work_experience_excluded_tools` — allowed in Technical Skills / Summary for ATS bridging,
      never falsified inside employer Experience bullets!)
  3. Tiered ATS JD Skill Coverage Gate (when `--jd-file` or `--tier1-skills` is supplied):
       - Gate A: 100% of Tier-1 prominent/must-have JD skills MUST appear in `Technical Skills`!
       - Gate B: Overall JD skill coverage (Tier 1 + Tier 2) MUST be >= `min_jd_skill_coverage` (default 80.0%)!
  4. Universal Senior-Engineer Technical, Grammar & 1-Line Skill/Project Wrap Checks.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from jd_skill_coverage import evaluate_jd_skill_coverage

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_PATH = SKILL_ROOT / "profile" / "profile_rules.json"
DEFAULT_PROFILE_MD = SKILL_ROOT / "profile" / "candidate_profile.md"

UNIVERSAL_BANNED_ANYWHERE = [
    (
        r"\bNoSQL\s+databases?\s*\(\s*(?:PostgreSQL|MySQL|SQLite|MariaDB|Oracle|SQL\s+Server)",
        "TECHNICAL BLUNDER: Relational SQL databases (PostgreSQL/MySQL/etc.) must NEVER be grouped under 'NoSQL databases (...)'!",
    ),
    (
        r"\bJUnit\s+unit\s+tests?\b",
        "Redundant phrasing 'JUnit unit tests' -> write 'JUnit tests' or 'JUnit and Mockito unit and integration tests'.",
    ),
    (
        r"~?\b\d+\.\d+\s*(?:YOE|years?\s+of\s+experience)\b|\bYOE\b",
        "Avoid informal decimal '1.4 YOE' / 'YOE' acronym on a formal resume -> write 'over X years of experience' or 'X+ years of experience'.",
    ),
    (
        r"(?<!\*)\*[^*\n]{2,60}\*(?!\*)",
        "Single-asterisk markdown (*...*) renders literal '*' in HTML/PDF -> use double asterisks (**...**) for bold!",
    ),
    (
        r"\*\*\s*(?:debugging|troubleshooting|issue\s+triaging|code\s+reviews?|technical\s+documentation|software\s+development|"
        r"critical\s+software\s+components?|0-1(?:\s+products?)?|information\s+security|live\s+integrations?|client\s+onboarding|"
        r"system\s+maintenance|problem[- ]solving|root[- ]cause\s+analysis|functional\s+qa|regression\s+tests?|software\s+performance|"
        r"accessibility|identify\s+model\s+gaps|deployment\s+and\s+integration)\s*\*\*",
        "ANTI-KEYWORD-SALAD FAIL: Never bold generic verbs/HR nouns (**debugging**, **code reviews**, **technical documentation**, **critical software components**, **0-1**)! Reserve **bold** strictly for concrete technologies, architectures, and quantified metrics.",
    ),
]

UNIVERSAL_BANNED_IN_SKILLS = [
    (
        r"\b\d+\s*[MBK]\+|\b\d+\+?\s*(?:million|billion|rows|repos|repositories|modules|users|requests)\b",
        "Metrics belong in Experience/Projects bullets, NOT inside Technical Skills rows!",
    ),
    (
        r"\b(?:Exploring|Actively\s+Learning|Familiar\s+With|Familiar|Coursework\s+Exposure|Learning)\s*:",
        "Do NOT put 'Exploring:' / 'Learning:' qualifiers in Technical Skills — list clean ATS skill keywords directly!",
    ),
    (
        r"\b(?:Problem[- ]Solving|Communication\s+Skills?|Interpersonal|Teamwork|Collaboration|Code\s+Reviews?|"
        r"Technical\s+Documentation|Technical\s+Docs|Issue\s+Triaging|Time\s+Management|Self[- ]Motivated|"
        r"Debugging|Troubleshooting|Performance\s+Optimization|Functional\s+QA|Accessibility|Client\s+Onboarding|"
        r"System\s+Maintenance|Root[- ]Cause\s+Analysis)\b",
        "Keep Technical Skills strictly technical — remove soft-skill/process filler ('Code Reviews', 'Technical Documentation', 'Debugging', 'Functional QA', 'Problem Solving', etc.)!",
    ),
]


def load_profile_rules(rules_path: Path) -> dict:
    if rules_path.exists():
        return json.loads(rules_path.read_text(encoding="utf-8"))
    return {}


def lint_spec(
    spec_path: Path,
    rules: dict,
    track: str = "auto",
    expected_name_override: str | None = None,
    expected_email_override: str | None = None,
    jd_text: str = "",
    role_title: str = "",
    tier1_skills: list[str] | None = None,
    tier2_skills: list[str] | None = None,
    min_jd_coverage_override: float | None = None,
    baseline_profile_text: str = "",
) -> tuple[list[str], dict | None]:
    errors: list[str] = []
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    full_text = json.dumps(spec, ensure_ascii=False)

    exp_name = expected_name_override if expected_name_override is not None else rules.get("expected_name", "")
    exp_email = expected_email_override if expected_email_override is not None else rules.get("expected_email", "")

    # 1. Header identity verification
    if exp_name and spec.get("name", "").strip().lower() != exp_name.strip().lower():
        errors.append(f"Header name mismatch: got '{spec.get('name')}', expected '{exp_name}'!")
    if exp_email and exp_email not in spec.get("contact", ""):
        errors.append(f"Header contact missing expected email '{exp_email}'!")

    # 2. Hard exclusions configured in profile_rules.json (e.g. unbuilt project names / non-SWE hardware)
    for entry in rules.get("blocked_patterns", []):
        pat = entry["pattern"] if isinstance(entry, dict) else str(entry)
        reason = (
            entry.get("reason", f"Hard-blocked pattern matched: {pat}")
            if isinstance(entry, dict)
            else f"Hard-blocked pattern matched: {pat}"
        )
        if re.search(pat, full_text, re.I):
            errors.append(f"HARD EXCLUSION LOCK: {reason}")

    # 3. Employer Work-Experience Scope Boundary:
    # Bridged / personal-only tools ARE allowed in `Technical Skills` & `Summary` for >=80% ATS match,
    # but MUST NOT be fabricated as past employer work bullets!
    exp_blob = " ".join(b for e in spec.get("experience", []) for b in e.get("bullets", []))
    for tool in rules.get("work_experience_excluded_tools", []):
        if tool and re.search(rf"(?<![A-Za-z0-9_]){re.escape(tool)}(?![A-Za-z0-9_+#])", exp_blob, re.I):
            errors.append(
                f"EMPLOYER SCOPE LOCK: '{tool}' is allowed in Technical Skills / Summary for ATS matching, "
                f"but must NOT be fabricated inside past employer Experience bullets!"
            )

    # 4. Headline & Summary human-quality / anti-keyword-salad checks
    max_hl_words = int(rules.get("max_headline_words", 6))
    headline = spec.get("headline", "").strip()
    if "—" in headline or " - " in headline or "|" in headline or len(headline.split()) > max_hl_words:
        errors.append(
            f"Stuffed headline '{headline}' -> keep a clean, natural role title (<= {max_hl_words} words, no '|' or '—' keyword stuffing)!"
        )

    summary = spec.get("summary", "").strip()
    if summary:
        sum_words = len(re.sub(r"\*\*", "", summary).split())
        sum_bolds = len(re.findall(r"\*\*(.+?)\*\*", summary))
        max_sum_words = int(rules.get("max_summary_words", 58))
        max_sum_bolds = int(rules.get("max_summary_bold_spans", 5))
        if sum_words > max_sum_words:
            errors.append(
                f"Bloated keyword-salad Summary ({sum_words} words > {max_sum_words}) -> write 2 crisp, human senior-engineer sentences (38-52 words)!"
            )
        if sum_bolds > max_sum_bolds:
            errors.append(
                f"Over-bolded Summary ({sum_bolds} bold spans > {max_sum_bolds}) -> bold at most 4-5 core pillars so it reads like a human engineer, not AI keyword soup!"
            )
        if len(spec.get("experience", [])) >= 1 and re.match(r"^\s*20\d{2}\b.{0,80}\bgraduate\b", summary, re.I):
            errors.append(
                "Do NOT open Summary with '20XX ... graduate' when candidate already has full-time Software Engineer work experience — lead directly with role & engineering strengths!"
            )
        for slop_pat, slop_msg in (
            (r"\bSoftware\s+Engineer\b[^.]{0,45}\bexperience\s+in\s+\*{0,2}software\s+development\b", "Tautological fluff 'Software Engineer with experience in software development' in Summary!"),
            (r"\banalyzing\s+software\s+requirements,\s*implementing\s+features\b", "Robotic JD-parroted clause 'analyzing software requirements, implementing features' in Summary!"),
            (r"\benhancing\s+and\s+maintaining\s+\*{0,2}critical\s+software\s+components\b", "Robotic JD-parroted clause 'enhancing and maintaining critical software components' in Summary!"),
            (r"\bissue\s+triaging\b", "Awkward JD-parroted phrase 'issue triaging' in Summary!"),
        ):
            if re.search(slop_pat, summary, re.I):
                errors.append(f"SUMMARY QUALITY FAIL: {slop_msg}")

    max_bullet_bolds = int(rules.get("max_bullet_bold_spans", 4))
    for e in spec.get("experience", []):
        for b in e.get("bullets", []):
            b_bolds = len(re.findall(r"\*\*(.+?)\*\*", b))
            if b_bolds > max_bullet_bolds:
                errors.append(
                    f"Over-bolded Experience bullet ({b_bolds} bold spans > {max_bullet_bolds}) -> bold only 2-3 core tech terms, never generic verbs/nouns: '{b[:80]}...'"
                )

    # 5. Universal + custom technical/grammar sanity checks
    for pat, msg in UNIVERSAL_BANNED_ANYWHERE:
        if re.search(pat, full_text, re.I):
            errors.append(msg)
    for entry in rules.get("custom_banned_anywhere", []):
        if re.search(entry["pattern"], full_text, re.I):
            errors.append(entry["reason"])

    # 6. Domain-phrase repetition guard
    for phrase in rules.get("repetition_watch_phrases", []):
        cnt = len(re.findall(re.escape(phrase), full_text, re.I))
        if cnt >= 2:
            errors.append(f"Repetition error: '{phrase}' appears {cnt} times on 1 page (mention once cleanly)!")

    # 7. Technical Skills purity & single-line orphan-wrap prevention
    max_skill_chars = int(rules.get("max_skill_row_chars", 118))
    track_exclusions = rules.get("track_excluded_skills", {}).get(track, [])
    custom_banned_skills = rules.get("custom_banned_in_skills", [])

    for sk in spec.get("skills", []):
        cat = sk.get("category", "").strip()
        items = sk.get("items", "").strip()
        combined = f"{cat}: {items}"
        for pat, msg in UNIVERSAL_BANNED_IN_SKILLS:
            if re.search(pat, combined, re.I):
                errors.append(f"[Skills '{cat}'] {msg} -> '{items}'")
        for entry in custom_banned_skills:
            if re.search(entry["pattern"], combined, re.I):
                errors.append(f"[Skills '{cat}'] {entry['reason']} -> '{items}'")
        # Only enforce track_exclusions if the JD itself did NOT ask for that skill!
        for ex_pat in track_exclusions:
            if re.search(ex_pat, combined, re.I) and not (jd_text and re.search(ex_pat, jd_text, re.I)):
                errors.append(f"[Skills '{cat}'] Off-track skill '{ex_pat}' should be omitted for --track {track}!")
        if len(combined) > max_skill_chars:
            errors.append(
                f"[Skills '{cat}'] Row length ({len(combined)} chars > {max_skill_chars}) risks a single-word "
                f"orphan wrap in PDF -> trim/rebalance '{combined}'!"
            )

    # 8. Projects count & single-line header length check
    min_projects = int(rules.get("min_projects", 0))
    max_proj_hdr = int(rules.get("max_project_header_chars", 102))
    projs = spec.get("projects", [])
    if len(projs) < min_projects:
        errors.append(f"Resume has {len(projs)} project(s), but profile_rules.json requires at least {min_projects}!")
    for pr in projs:
        p_hdr_len = len(pr.get("name", "")) + len(pr.get("stack", "")) + len(pr.get("tag", ""))
        if p_hdr_len > max_proj_hdr:
            errors.append(
                f"[Project '{pr.get('name')}'] Header length ({p_hdr_len} > {max_proj_hdr}) wraps onto 2 lines -> shorten stack/tag!"
            )

    # 9. Tiered ATS JD Skill Coverage Gate (100% Tier-1 in Technical Skills + >=80% Overall JD Skills)
    cov_report = None
    if jd_text or tier1_skills or tier2_skills:
        min_cov = (
            float(min_jd_coverage_override)
            if min_jd_coverage_override is not None
            else float(rules.get("min_jd_skill_coverage", 80.0))
        )
        req_t1 = bool(rules.get("require_100pct_tier1_in_skills", True))
        cov_report = evaluate_jd_skill_coverage(
            jd_text=jd_text,
            resume_spec_or_text=spec,
            role_title=role_title,
            explicit_tier1_skills=tier1_skills,
            explicit_tier2_skills=tier2_skills,
            baseline_profile_text=baseline_profile_text,
            min_coverage_pct=min_cov,
            require_100pct_tier1_in_skills=req_t1,
        )
        if not cov_report["passes_tier1_gate"]:
            missing_t1 = ", ".join(cov_report["tier1_missing_from_skills_section"])
            errors.append(
                f"TIER-1 ATS SKILL GATE FAIL: Missing prominent Tier-1 JD skill(s) from Technical Skills section: "
                f"[{missing_t1}]! 100% of Tier-1 prominent skills MUST appear in Technical Skills."
            )
        if not cov_report["passes_overall_gate"]:
            missing_all = ", ".join(cov_report["missing_skills"])
            errors.append(
                f"80% ATS COVERAGE GATE FAIL: Resume covers {cov_report['coverage_pct']}% "
                f"({cov_report['matched_count']}/{cov_report['total_jd_skills']}) of JD skills "
                f"(must be >= {min_cov}%). Add prominent missing skills to Technical Skills: [{missing_all}]!"
            )

    return errors, cov_report


def _load_jd_from_arg(jd_file: str | None, jd_index: int) -> tuple[str, str]:
    if not jd_file:
        return "", ""
    raw = Path(jd_file).read_text(encoding="utf-8")
    if jd_file.endswith(".json"):
        parsed = json.loads(raw)
        if isinstance(parsed, list) and parsed:
            it = parsed[jd_index]
            if isinstance(it, dict):
                return it.get("jdText", ""), (it.get("title", "") or it.get("role", ""))
            return str(it), ""
        if isinstance(parsed, dict):
            return parsed.get("jdText", ""), (parsed.get("title", "") or parsed.get("role", ""))
    return raw, ""


def main():
    parser = argparse.ArgumentParser(description="Lint resume spec JSONs for quality and >=80% Tiered ATS JD skill coverage")
    parser.add_argument("files", nargs="+", help="Spec JSON file(s) to lint")
    parser.add_argument("--profile-rules", default=str(DEFAULT_RULES_PATH), help="Path to profile_rules.json")
    parser.add_argument("--baseline-profile", default=str(DEFAULT_PROFILE_MD), help="Path to candidate_profile.md")
    parser.add_argument("--track", default="auto", help="Target role track (auto, java, fullstack, web, python, genai, devops)")
    parser.add_argument("--expected-name", default=None, help="One-off override for expected header name")
    parser.add_argument("--expected-email", default=None, help="One-off override for expected header email")
    parser.add_argument("--jd-file", default=None, help="Optional JD text/JSON file to enforce >=80% ATS skill coverage")
    parser.add_argument("--jd-index", type=int, default=0, help="Index inside --jd-file JSON list")
    parser.add_argument("--role-title", default="", help="Optional role title for Tier-1 detection")
    parser.add_argument("--tier1-skills", default=None, help="Optional comma-separated explicit Tier-1 JD skills")
    parser.add_argument("--tier2-skills", default=None, help="Optional comma-separated explicit Tier-2 JD skills")
    parser.add_argument("--min-jd-coverage", type=float, default=None, help="Override minimum JD skill coverage % (default 80.0)")
    args = parser.parse_args()

    rules = load_profile_rules(Path(args.profile_rules))
    baseline_txt = Path(args.baseline_profile).read_text(encoding="utf-8") if Path(args.baseline_profile).exists() else ""
    jd_txt, auto_title = _load_jd_from_arg(args.jd_file, args.jd_index)
    r_title = args.role_title or auto_title
    t1 = [x.strip() for x in args.tier1_skills.split(",") if x.strip()] if args.tier1_skills else None
    t2 = [x.strip() for x in args.tier2_skills.split(",") if x.strip()] if args.tier2_skills else None

    failed = False
    for f in args.files:
        p = Path(f)
        errs, cov = lint_spec(
            spec_path=p,
            rules=rules,
            track=args.track,
            expected_name_override=args.expected_name,
            expected_email_override=args.expected_email,
            jd_text=jd_txt,
            role_title=r_title,
            tier1_skills=t1,
            tier2_skills=t2,
            min_jd_coverage_override=args.min_jd_coverage,
            baseline_profile_text=baseline_txt,
        )
        if errs:
            failed = True
            print(f"[FAIL] {p.name}:")
            for e in errs:
                print(f"   - {e}")
        else:
            cov_msg = ""
            if cov and cov["total_jd_skills"] > 0:
                prep = (
                    f" | 1-Week Prep: {', '.join(cov['bridged_ramp_up_skills'])}"
                    if cov["bridged_ramp_up_skills"]
                    else ""
                )
                cov_msg = (
                    f" | ATS JD Coverage={cov['coverage_pct']}% ({cov['matched_count']}/{cov['total_jd_skills']}), "
                    f"Tier-1 in Skills={cov['tier1_in_skills_pct']}%{prep}"
                )
            print(f"[PASS] {p.name} (0 technical-sanity, scope, or line-wrap issues{cov_msg})")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
