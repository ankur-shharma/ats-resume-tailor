#!/usr/bin/env python3
"""
Candidate Profile Onboarding & Validation Helper for ats-resume-tailor.
Modes:
  1. --check                 : Verifies whether profile/candidate_profile.md and profile/profile_rules.json exist.
                               Exits 0 if ready, or exits 2 ("ONBOARDING_REQUIRED") on first run.
  2. --extract-pdf <pdf>     : Extracts raw text from a user's existing PDF resume so the AI agent can draft
                               profile/candidate_profile.md and profile/profile_rules.json accurately.
  3. --init-from-example     : Copies examples/sample_candidate_profile.md and examples/sample_profile_rules.json
                               into profile/ for manual editing.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path
from pypdf import PdfReader

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROFILE_MD = SKILL_ROOT / "profile" / "candidate_profile.md"
DEFAULT_RULES_JSON = SKILL_ROOT / "profile" / "profile_rules.json"


def check_profile(profile_md: Path, rules_json: Path) -> int:
    missing = []
    if not profile_md.exists():
        missing.append(str(profile_md))
    if not rules_json.exists():
        missing.append(str(rules_json))
    if missing:
        print("STATUS: ONBOARDING_REQUIRED")
        print("Missing local gitignored profile files:")
        for m in missing:
            print(f"  - {m}")
        print(
            "\nNext step: Ask the user to share their base resume (PDF/DOCX/Markdown/text), "
            "run `init_profile.py --extract-pdf <path>` if PDF, confirm any blocked/unverified skills, "
            "and write `profile/candidate_profile.md` + `profile/profile_rules.json`."
        )
        return 2

    try:
        rules = json.loads(rules_json.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"STATUS: INVALID_RULES_JSON ({exc})")
        return 1

    name = rules.get("expected_name", "").strip()
    email = rules.get("expected_email", "").strip()
    if not name or not email or "example.com" in email.lower():
        print(
            "STATUS: ONBOARDING_INCOMPLETE — `profile/profile_rules.json` still has placeholder "
            "`expected_name` or `expected_email`."
        )
        return 2

    md_len = len(profile_md.read_text(encoding="utf-8").strip())
    if md_len < 200:
        print("STATUS: ONBOARDING_INCOMPLETE — `profile/candidate_profile.md` is under 200 chars.")
        return 2

    print(
        f"STATUS: READY | Candidate='{name}' | Email='{email}' | "
        f"BlockedRules={len(rules.get('blocked_patterns', []))} | ProfileChars={md_len}"
    )
    return 0


def extract_pdf(pdf_path: Path, out_path: Path | None) -> int:
    if not pdf_path.exists():
        print(f"Error: PDF not found: {pdf_path}", file=sys.stderr)
        return 1
    reader = PdfReader(str(pdf_path))
    pages_txt = []
    for idx, page in enumerate(reader.pages, 1):
        pages_txt.append(f"--- PAGE {idx} ---\n{page.extract_text() or ''}")
    full_text = "\n\n".join(pages_txt).strip()
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(full_text, encoding="utf-8")
        print(f"Extracted {len(reader.pages)} page(s) ({len(full_text)} chars) -> {out_path}")
    else:
        print(full_text)
    return 0


def init_from_example(profile_md: Path, rules_json: Path, force: bool = False) -> int:
    ex_md = SKILL_ROOT / "examples" / "sample_candidate_profile.md"
    ex_rules = SKILL_ROOT / "examples" / "sample_profile_rules.json"
    profile_md.parent.mkdir(parents=True, exist_ok=True)
    for src, dst in ((ex_md, profile_md), (ex_rules, rules_json)):
        if dst.exists() and not force:
            print(f"Skipping existing {dst} (pass --force to overwrite)")
        else:
            shutil.copyfile(src, dst)
            print(f"Initialized {dst} from {src.name}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Initialize or validate candidate profile for ats-resume-tailor")
    parser.add_argument("--check", action="store_true", help="Check if candidate profile is configured")
    parser.add_argument("--extract-pdf", help="Extract raw text from an existing base resume PDF")
    parser.add_argument("--out", help="Optional output file path for --extract-pdf")
    parser.add_argument("--init-from-example", action="store_true", help="Copy sample profile templates to profile/")
    parser.add_argument("--force", action="store_true", help="Overwrite existing profile files with --init-from-example")
    parser.add_argument("--profile-md", default=str(DEFAULT_PROFILE_MD), help="Path to candidate_profile.md")
    parser.add_argument("--profile-rules", default=str(DEFAULT_RULES_JSON), help="Path to profile_rules.json")
    args = parser.parse_args()

    p_md = Path(args.profile_md)
    p_rules = Path(args.profile_rules)

    if args.extract_pdf:
        sys.exit(extract_pdf(Path(args.extract_pdf), Path(args.out) if args.out else None))
    if args.init_from_example:
        sys.exit(init_from_example(p_md, p_rules, force=args.force))
    sys.exit(check_profile(p_md, p_rules))


if __name__ == "__main__":
    main()
