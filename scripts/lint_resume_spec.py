#!/usr/bin/env python3
"""
Profile-Driven Zero-Fabrication, Technical-Sanity, Grammar & Single-Line Layout Linter
for ats-resume-tailor.

Loads per-user rules from `profile/profile_rules.json` (zero hardcoded candidate PII in code)
and enforces both candidate-specific ground truth AND universal senior-engineer resume rules
BEFORE any PDF is rendered.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_PATH = SKILL_ROOT / "profile" / "profile_rules.json"

# Universal senior-engineer technical & formatting sanity rules (apply to ALL candidates)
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
]

UNIVERSAL_BANNED_IN_SKILLS = [
    (
        r"\b\d+\s*[MBK]\+|\b\d+\+?\s*(?:million|billion|rows|repos|repositories|modules|users|requests)\b",
        "Metrics belong in Experience/Projects bullets, NOT inside Technical Skills rows!",
    ),
    (
        r"\b(?:Exploring|Actively\s+Learning|Familiar\s+With|Familiar|Coursework\s+Exposure|Learning)\s*:",
        "Do NOT put 'Exploring:' / 'Familiar:' wishlists in Technical Skills — list verified tools only!",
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
) -> list[str]:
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

    # 2. Candidate-specific Zero-Fabrication Lock (blocked skills/projects/embellishments)
    for entry in rules.get("blocked_patterns", []):
        pat = entry["pattern"] if isinstance(entry, dict) else str(entry)
        reason = (
            entry.get("reason", f"Blocked unverified pattern matched: {pat}")
            if isinstance(entry, dict)
            else f"Blocked unverified skill/claim matched: {pat}"
        )
        if re.search(pat, full_text, re.I):
            errors.append(f"ZERO-FABRICATION LOCK: {reason}")

    # 3. Tools allowed ONLY in personal projects / Skills (forbidden inside work Experience bullets)
    exp_blob = " ".join(b for e in spec.get("experience", []) for b in e.get("bullets", []))
    for tool in rules.get("work_experience_excluded_tools", []):
        if tool and re.search(rf"\b{re.escape(tool)}\b", exp_blob, re.I):
            errors.append(
                f"SCOPE LOCK: '{tool}' is marked personal-project/skills-only in profile_rules.json — "
                f"do NOT claim it inside work Experience bullets!"
            )

    # 4. Headline cleanliness (natural role title, no keyword-stuffed em-dash lists)
    max_hl_words = int(rules.get("max_headline_words", 6))
    headline = spec.get("headline", "").strip()
    if "—" in headline or " - " in headline or "|" in headline or len(headline.split()) > max_hl_words:
        errors.append(
            f"Stuffed headline '{headline}' -> keep a clean, natural role title (<= {max_hl_words} words, no '|' or '—' keyword stuffing)!"
        )

    # 5. Universal + profile-configured technical/grammar checks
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
        for ex_pat in track_exclusions:
            if re.search(ex_pat, combined, re.I):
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

    return errors


def main():
    parser = argparse.ArgumentParser(description="Lint resume spec JSONs against candidate profile rules")
    parser.add_argument("files", nargs="+", help="Spec JSON file(s) to lint")
    parser.add_argument("--profile-rules", default=str(DEFAULT_RULES_PATH), help="Path to profile_rules.json")
    parser.add_argument(
        "--track",
        default="auto",
        help="Target role track (e.g. auto, backend, java, fullstack, web, python, genai, data, devops, mobile)",
    )
    parser.add_argument("--expected-name", default=None, help="One-off override for expected header name")
    parser.add_argument("--expected-email", default=None, help="One-off override for expected header email")
    args = parser.parse_args()

    rules = load_profile_rules(Path(args.profile_rules))
    failed = False
    for f in args.files:
        p = Path(f)
        errs = lint_spec(p, rules, args.track, args.expected_name, args.expected_email)
        if errs:
            failed = True
            print(f"[FAIL] {p.name}:")
            for e in errs:
                print(f"   - {e}")
        else:
            print(f"[PASS] {p.name} (0 fabrication, technical-sanity, repetition, or line-wrap issues)")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
