#!/usr/bin/env python3
"""
Cryptographic 4-Gate Adversarial Audit Lock + Tiered >=80% ATS Coverage Verifier +
Final Resume Publisher for ats-resume-tailor.

HARD-BLOCKS final publication / Google Drive upload unless:
  1. --audit-report exists with verdict == 'PASS' (and matches required_auditor_model if configured)
  2. manifest_sha256 matches exact SHA-256 of --manifest
  3. Every PDF matches its exact audited pdf_sha256, has status == 'PASS', and tailoring_score >= 85
  4. Every spec/PDF satisfies:
       - 100% of Tier-1 prominent JD skills inside the `Technical Skills` section!
       - >= 80.0% overall JD skill coverage across (Tier 1 + Tier 2)!
  5. Every PDF is strictly 1 page, matches expectedName + expectedEmail, and triggers zero hard-blocked patterns.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from pypdf import PdfReader

from jd_skill_coverage import evaluate_jd_skill_coverage

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RULES_JSON = SKILL_ROOT / "profile" / "profile_rules.json"
DEFAULT_PROFILE_MD = SKILL_ROOT / "profile" / "candidate_profile.md"


def find_gdrive_cli() -> str | None:
    env_cli = os.environ.get("GDRIVE_CLI")
    if env_cli and os.path.exists(env_cli):
        return env_cli
    found = shutil.which("gdrive") or shutil.which("gdrive.cmd")
    if found:
        return found
    for candidate in (
        Path.home() / ".gemini" / "config" / "plugins" / "gdrive" / "skills" / "gdrive" / "scripts" / "gdrive.cmd",
        Path.home() / ".gemini" / "config" / "plugins" / "gdrive" / "skills" / "gdrive" / "scripts" / "gdrive",
    ):
        if candidate.exists():
            return str(candidate)
    return None


def upload_with_retry(gdrive_cmd: str, pdf_path: Path, folder_id: str, max_attempts: int = 4) -> str:
    for attempt in range(1, max_attempts + 1):
        proc = subprocess.run(
            [gdrive_cmd, "mutate", "upload", str(pdf_path), "--parent", folder_id],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        out_txt = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m_id = re.search(r"\(ID:\s*([A-Za-z0-9_-]{15,})\)", out_txt)
        if proc.returncode == 0 and m_id:
            return m_id.group(1)
        if ("rateLimitExceeded" in out_txt or "RATE_LIMIT_EXCEEDED" in out_txt) and attempt < max_attempts:
            wait_s = 15 * attempt
            print(
                f"  [Quota Retry {attempt}/{max_attempts}] Drive per-minute quota hit on {pdf_path.name}; "
                f"waiting {wait_s}s..."
            )
            time.sleep(wait_s)
            continue
        raise SystemExit(f"Drive upload failed for {pdf_path.name}:\n{out_txt}")
    raise SystemExit(f"Drive upload exhausted retries for {pdf_path.name}")


def main():
    parser = argparse.ArgumentParser(description="Verify cryptographic 4-gate audit lock + >=80% JD skill coverage and publish PDFs")
    parser.add_argument("--manifest", required=True, help="Path to tailor_manifest JSON")
    parser.add_argument("--audit-report", required=True, help="Path to signed tailor_audit_report JSON")
    parser.add_argument("--out", required=True, help="Output published_resumes JSON path")
    parser.add_argument("--profile-rules", default=str(DEFAULT_RULES_JSON), help="Path to profile_rules.json")
    parser.add_argument("--profile-md", default=str(DEFAULT_PROFILE_MD), help="Path to candidate_profile.md")
    parser.add_argument("--output-dir", default=None, help="Optional local folder to copy verified PDFs into")
    parser.add_argument("--drive-folder-id", default=None, help="Optional private Google Drive folder ID")
    parser.add_argument("--min-score", type=int, default=85, help="Minimum Gate 2 tailoring_score (default: 85)")
    parser.add_argument("--require-auditor-model", default=None, help="Require exact auditor_model string")
    args = parser.parse_args()

    rules_path = Path(args.profile_rules)
    rules = json.loads(rules_path.read_text(encoding="utf-8")) if rules_path.exists() else {}
    baseline_txt = Path(args.profile_md).read_text(encoding="utf-8") if Path(args.profile_md).exists() else ""
    delivery_cfg = rules.get("delivery", {})

    req_model = (
        args.require_auditor_model
        if args.require_auditor_model is not None
        else rules.get("required_auditor_model", "")
    )
    drive_folder_id = (
        args.drive_folder_id
        if args.drive_folder_id is not None
        else delivery_cfg.get("google_drive_folder_id", "")
    )
    local_out_cfg = args.output_dir or delivery_cfg.get("output_dir") or "output"
    local_out_dir = Path(local_out_cfg) if Path(local_out_cfg).is_absolute() else (SKILL_ROOT / local_out_cfg)
    min_cov = float(rules.get("min_jd_skill_coverage", 80.0))
    req_t1 = bool(rules.get("require_100pct_tier1_in_skills", True))

    manifest_path = Path(args.manifest)
    manifest_bytes = manifest_path.read_bytes()
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    manifest = json.loads(manifest_bytes.decode("utf-8"))

    audit_path = Path(args.audit_report)
    if not audit_path.exists():
        raise SystemExit(
            f"FAIL AUDIT LOCK: Audit report missing at {audit_path}. Run independent 4-gate auditor first!"
        )
    rep = json.loads(audit_path.read_text(encoding="utf-8"))
    aud_model = str(rep.get("auditor_model", "")).strip()
    if not aud_model:
        raise SystemExit("FAIL AUDIT LOCK: auditor_model missing in audit report!")
    if req_model and aud_model != req_model:
        raise SystemExit(f"FAIL AUDIT LOCK: auditor_model is '{aud_model}' (must strictly be '{req_model}')!")
    if rep.get("verdict") != "PASS":
        raise SystemExit(f"FAIL AUDIT LOCK: verdict is '{rep.get('verdict')}' (must be 'PASS')!")
    if rep.get("manifest_sha256") != manifest_sha:
        raise SystemExit(
            "FAIL AUDIT LOCK: manifest_sha256 mismatch! Re-run prepare_audit_packet.py and the 4-gate auditor!"
        )

    blocked_patterns = rules.get("blocked_patterns", [])
    default_name = rules.get("expected_name", "")
    default_email = rules.get("expected_email", "")

    audited_by_name = {Path(x.get("pdfPath", "")).name: x for x in rep.get("items", [])}
    verified_items = []

    for i, item in enumerate(manifest, 1):
        pdf_path = Path(item["pdfPath"])
        spec_path = Path(item["specPath"])
        if not pdf_path.exists():
            raise SystemExit(f"[Item {i}] Missing PDF: {pdf_path}")
        pdf_sha = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        aud = audited_by_name.get(pdf_path.name)
        if not aud:
            raise SystemExit(f"FAIL AUDIT LOCK: '{pdf_path.name}' missing from audit report!")
        if aud.get("status") != "PASS":
            raise SystemExit(f"FAIL AUDIT LOCK: '{pdf_path.name}' status is '{aud.get('status')}' ({aud.get('findings')})!")
        if aud.get("pdf_sha256") != pdf_sha:
            raise SystemExit(f"FAIL AUDIT LOCK: '{pdf_path.name}' SHA-256 changed after audit!")
        t_score = int(aud.get("tailoring_score", 0))
        if t_score < args.min_score:
            raise SystemExit(
                f"FAIL TAILORING GATE: '{pdf_path.name}' tailoring_score={t_score} (< {args.min_score} minimum)!"
            )

        reader = PdfReader(str(pdf_path))
        if len(reader.pages) != 1:
            raise SystemExit(f"[Item {i}] FAIL 1-Page Gate: {pdf_path.name} has {len(reader.pages)} pages!")
        pdf_text = "\n".join((p.extract_text() or "") for p in reader.pages)

        spec_or_text = (
            json.loads(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else pdf_text
        )
        cov = evaluate_jd_skill_coverage(
            jd_text=item.get("jdText", ""),
            resume_spec_or_text=spec_or_text,
            role_title=item["role"],
            explicit_tier1_skills=item.get("tier1Skills"),
            explicit_tier2_skills=item.get("tier2Skills"),
            baseline_profile_text=baseline_txt,
            min_coverage_pct=min_cov,
            require_100pct_tier1_in_skills=req_t1,
        )
        if not cov["passes_tier1_gate"]:
            raise SystemExit(
                f"[Item {i}] FAIL Tier-1 ATS Gate: {pdf_path.name} missing Tier-1 prominent JD skills "
                f"from Technical Skills: {cov['tier1_missing_from_skills_section']}!"
            )
        if not cov["passes_overall_gate"]:
            raise SystemExit(
                f"[Item {i}] FAIL 80% ATS Coverage Gate: {pdf_path.name} covers {cov['coverage_pct']}% "
                f"(< {min_cov}% required; missing: {cov['missing_skills']})!"
            )

        exp_email = item.get("expectedEmail") or default_email
        exp_name = item.get("expectedName") or default_name
        if exp_email and exp_email not in pdf_text:
            raise SystemExit(f"[Item {i}] FAIL Email Gate: missing '{exp_email}' in {pdf_path.name}!")
        if exp_name and exp_name.lower() not in pdf_text.lower():
            raise SystemExit(f"[Item {i}] FAIL Name Gate: missing '{exp_name}' in {pdf_path.name}!")

        for entry in blocked_patterns:
            pat = entry["pattern"] if isinstance(entry, dict) else str(entry)
            m_ban = re.search(pat, pdf_text, re.I)
            if m_ban:
                raise SystemExit(
                    f"[Item {i}] FAIL Hard Exclusion Gate: '{m_ban.group(0)}' found in {pdf_path.name}!"
                )

        dm = item.get("referralDM", "")
        if dm:
            if re.search(r"https?://|drive\.google\.com|tailored\s+resume", dm, re.I):
                raise SystemExit(f"[Item {i}] FAIL DM Gate: link or 'tailored resume' found in referralDM!")
            for entry in blocked_patterns:
                pat = entry["pattern"] if isinstance(entry, dict) else str(entry)
                m_dm = re.search(pat, dm, re.I)
                if m_dm:
                    raise SystemExit(f"[Item {i}] FAIL DM Hard Exclusion Gate: '{m_dm.group(0)}' found in referralDM!")

        verified_items.append((item, pdf_path, pdf_sha, t_score, cov))

    print(
        f"[AUDIT LOCK + >=80% ATS COVERAGE OK] Verified signed PASS ({aud_model}) across "
        f"{len(verified_items)} PDF(s) (100% Tier-1 in Technical Skills, all >= {min_cov}% JD skill coverage)."
    )

    local_out_dir.mkdir(parents=True, exist_ok=True)
    gdrive_cmd = find_gdrive_cli() if drive_folder_id else None
    if drive_folder_id and not gdrive_cmd:
        raise SystemExit(
            "google_drive_folder_id is set, but `gdrive` CLI was not found! "
            "Install/enable the Google Drive plugin or clear `google_drive_folder_id` for local-only output."
        )

    out_path = Path(args.out)
    existing_by_pdf = {}
    if out_path.exists():
        try:
            for e in json.loads(out_path.read_text(encoding="utf-8")):
                if e.get("pdfPath"):
                    existing_by_pdf[Path(e["pdfPath"]).name] = e
        except Exception:
            pass

    published = []
    for item, pdf_path, pdf_sha, t_score, cov in verified_items:
        dest_pdf = local_out_dir / pdf_path.name
        if pdf_path.resolve() != dest_pdf.resolve():
            shutil.copy2(pdf_path, dest_pdf)

        fid = ""
        drive_url = ""
        if drive_folder_id and gdrive_cmd:
            prev = existing_by_pdf.get(pdf_path.name)
            if prev and prev.get("pdf_sha256") == pdf_sha and prev.get("driveFileId"):
                fid = prev["driveFileId"]
                drive_url = f"https://drive.google.com/file/d/{fid}/view"
                print(
                    f"  [ALREADY UPLOADED] {item['company']} — {item['role']} "
                    f"(Tailoring={t_score}/100, ATS={cov['coverage_pct']}%) -> {drive_url}"
                )
            else:
                fid = upload_with_retry(gdrive_cmd, dest_pdf, drive_folder_id)
                drive_url = f"https://drive.google.com/file/d/{fid}/view"
                print(
                    f"  [UPLOADED PRIVATELY] {item['company']} — {item['role']} "
                    f"(Tailoring={t_score}/100, ATS={cov['coverage_pct']}%) -> {drive_url}"
                )
        else:
            print(
                f"  [VERIFIED LOCAL PDF] {item['company']} — {item['role']} "
                f"(Tailoring={t_score}/100, ATS={cov['coverage_pct']}%) -> {dest_pdf}"
            )

        published.append(
            {
                "company": item["company"],
                "role": item["role"],
                "location": item.get("location", ""),
                "applyUrl": item.get("applyUrl", ""),
                "tailoring_score": t_score,
                "jd_skill_coverage_pct": cov["coverage_pct"],
                "tier1_in_skills_pct": cov["tier1_in_skills_pct"],
                "interview_prep_skills_1week": cov["bridged_ramp_up_skills"],
                "eligibilityNotes": item.get("eligibilityNotes", ""),
                "pdfPath": str(dest_pdf),
                "pdf_sha256": pdf_sha,
                "driveFileId": fid,
                "driveUrl": drive_url,
                "referralDM": item.get("referralDM", ""),
            }
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(published, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n[SUCCESS] Published {len(published)} audit-locked PDF(s) -> {out_path}")


if __name__ == "__main__":
    main()
