#!/usr/bin/env python3
"""
Cryptographic SHA-256 4-Gate Audit Packet Builder for ats-resume-tailor.
Embeds:
  - manifest_sha256: SHA-256 of the exact tailor_manifest JSON bytes
  - candidate_profile_path & profile_rules_path (resolved relative to skill root or CLI overrides)
  - Per-item pdf_sha256, pdf_pages, pdf_extracted_text, spec JSON, competencyMap, eligibilityNotes,
    referralDM, expectedName, expectedEmail, and full untruncated jdText
So an independent zero-context adversarial auditor can verify all 4 gates:
  Gate 1: Zero-Fabrication & Canonical Identity
  Gate 2: True JD Tailoring & Bullet Priority (tailoring_score >= 85)
  Gate 3: Senior-Engineer Technical & Grammar Sanity
  Gate 4: Visual 1-Page PDF Layout (95-97% vertical fill, zero orphan skill wraps)
"""

import argparse
import hashlib
import json
from pathlib import Path
from pypdf import PdfReader

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROFILE_MD = SKILL_ROOT / "profile" / "candidate_profile.md"
DEFAULT_RULES_JSON = SKILL_ROOT / "profile" / "profile_rules.json"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Build SHA-256 hashed 4-gate audit packet")
    parser.add_argument("--manifest", required=True, help="Path to tailor_manifest JSON")
    parser.add_argument("--out", required=True, help="Output tailor_audit_packet JSON path")
    parser.add_argument("--profile-md", default=str(DEFAULT_PROFILE_MD), help="Path to candidate_profile.md")
    parser.add_argument("--profile-rules", default=str(DEFAULT_RULES_JSON), help="Path to profile_rules.json")
    args = parser.parse_args()

    rules_path = Path(args.profile_rules)
    rules = json.loads(rules_path.read_text(encoding="utf-8")) if rules_path.exists() else {}
    default_name = rules.get("expected_name", "")
    default_email = rules.get("expected_email", "")

    manifest_path = Path(args.manifest)
    manifest_bytes = manifest_path.read_bytes()
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    manifest = json.loads(manifest_bytes.decode("utf-8"))

    items = []
    for i, item in enumerate(manifest, 1):
        pdf_path = Path(item["pdfPath"])
        spec_path = Path(item["specPath"])
        if not pdf_path.exists():
            raise SystemExit(f"[Item {i}] Missing PDF: {pdf_path}")
        if not spec_path.exists():
            raise SystemExit(f"[Item {i}] Missing Spec JSON: {spec_path}")

        pdf_sha = sha256_file(pdf_path)
        reader = PdfReader(str(pdf_path))
        pdf_text = "\n".join((p.extract_text() or "") for p in reader.pages)
        spec_obj = json.loads(spec_path.read_text(encoding="utf-8"))

        items.append(
            {
                "index": i,
                "slug": item.get("slug") or pdf_path.stem,
                "company": item["company"],
                "role": item["role"],
                "location": item.get("location", ""),
                "applyUrl": item.get("applyUrl", ""),
                "track": item.get("track", "auto"),
                "expectedName": item.get("expectedName") or default_name,
                "expectedEmail": item.get("expectedEmail") or default_email,
                "eligibilityNotes": item.get("eligibilityNotes", ""),
                "competencyMap": item.get("competencyMap", []),
                "referralDM": item.get("referralDM", ""),
                "specPath": str(spec_path),
                "spec": spec_obj,
                "pdfPath": str(pdf_path),
                "pdf_sha256": pdf_sha,
                "pdf_pages": len(reader.pages),
                "pdf_extracted_text": pdf_text,
                "jdText": item.get("jdText", ""),
            }
        )

    packet = {
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest_sha,
        "candidate_profile_path": str(Path(args.profile_md).resolve()),
        "profile_rules_path": str(rules_path.resolve()),
        "item_count": len(items),
        "items": items,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[AuditPacket] Wrote {len(items)} item(s) | manifest_sha256={manifest_sha[:16]}... -> {out_path}")


if __name__ == "__main__":
    main()
