#!/usr/bin/env python3
"""
Cross-Platform 10-Step Max-Fill Auto-Calibrating 1-Page ATS PDF Renderer
for ats-resume-tailor (Windows, macOS, Linux).

Renders a clean, single-column ATS-friendly serif resume via headless Chrome / Edge / Chromium,
stepping from generous 10.15pt spacing down in fine increments until the content fits strictly on
1 page — mathematically achieving ~94-98% vertical fill with ZERO blank bottom gap.
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path
from pypdf import PdfReader

from browser_utils import print_html_to_pdf
from verify_pdf_fill import check_pdf

# 10-step typography ladder: starts generous and steps down until len(pages) == 1
PRESETS = [
    {"margin": "0.40in 0.46in 0.36in 0.46in", "font": "10.15pt", "lh": "1.38", "secTop": "13px", "entryMb": "6.5px", "projMb": "5.5px", "liMb": "3.6px", "skMb": "3.0px"},
    {"margin": "0.39in 0.46in 0.35in 0.46in", "font": "9.95pt",  "lh": "1.36", "secTop": "12px", "entryMb": "6.0px", "projMb": "5.0px", "liMb": "3.3px", "skMb": "2.8px"},
    {"margin": "0.38in 0.45in 0.34in 0.45in", "font": "9.80pt",  "lh": "1.34", "secTop": "11px", "entryMb": "5.5px", "projMb": "4.5px", "liMb": "3.0px", "skMb": "2.6px"},
    {"margin": "0.37in 0.45in 0.33in 0.45in", "font": "9.65pt",  "lh": "1.32", "secTop": "10px", "entryMb": "5.2px", "projMb": "4.2px", "liMb": "2.7px", "skMb": "2.4px"},
    {"margin": "0.36in 0.45in 0.32in 0.45in", "font": "9.50pt",  "lh": "1.30", "secTop": "9px",  "entryMb": "4.8px", "projMb": "4.0px", "liMb": "2.4px", "skMb": "2.2px"},
    {"margin": "0.35in 0.45in 0.31in 0.45in", "font": "9.35pt",  "lh": "1.28", "secTop": "8px",  "entryMb": "4.5px", "projMb": "3.8px", "liMb": "2.2px", "skMb": "2.0px"},
    {"margin": "0.34in 0.45in 0.30in 0.45in", "font": "9.20pt",  "lh": "1.26", "secTop": "7.5px","entryMb": "4.5px", "projMb": "3.5px", "liMb": "2.0px", "skMb": "1.8px"},
    {"margin": "0.32in 0.44in 0.28in 0.44in", "font": "9.05pt",  "lh": "1.23", "secTop": "6.5px","entryMb": "4.0px", "projMb": "3.2px", "liMb": "1.7px", "skMb": "1.6px"},
    {"margin": "0.30in 0.43in 0.26in 0.43in", "font": "8.90pt",  "lh": "1.21", "secTop": "5.5px","entryMb": "3.8px", "projMb": "3.0px", "liMb": "1.5px", "skMb": "1.5px"},
    {"margin": "0.28in 0.41in 0.24in 0.41in", "font": "8.75pt",  "lh": "1.19", "secTop": "5.0px","entryMb": "3.5px", "projMb": "2.8px", "liMb": "1.3px", "skMb": "1.3px"},
]


def esc(val: str | None) -> str:
    return html.escape(str(val or ""), quote=True)


def fmt_bold(val: str | None) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(val))


def fmt_contact(val: str | None) -> str:
    txt = esc(val)
    txt = re.sub(
        r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})",
        r'<a class="contact-link" href="mailto:\1">\1</a>',
        txt,
    )
    txt = re.sub(
        r"(?<!href=&quot;)(?:https?://)?((?:www\.)?(?:linkedin\.com|github\.com)/[A-Za-z0-9_./-]+)",
        r'<a class="contact-link" href="https://\1">\1</a>',
        txt,
    )
    return txt


def build_html(spec: dict, pr: dict, page_size: str = "Letter") -> str:
    sections_html: list[str] = []

    if spec.get("summary"):
        sections_html.append(
            f'<div class="section"><div class="section-title">Summary</div>'
            f'<p class="summary">{fmt_bold(spec["summary"])}</p></div>'
        )

    if spec.get("experience"):
        entries = []
        for exp in spec["experience"]:
            lis = "\n".join(f"<li>{fmt_bold(b)}</li>" for b in exp.get("bullets", []))
            entries.append(
                f"""<div class="entry">
                  <div class="entry-header">
                    <span class="org">{esc(exp.get("company"))}</span>
                    <span class="date">{esc(exp.get("dates"))}</span>
                  </div>
                  <div class="entry-sub">
                    <span class="role">{esc(exp.get("role"))}</span>
                    <span class="loc">{esc(exp.get("location"))}</span>
                  </div>
                  <ul>{lis}</ul>
                </div>"""
            )
        sections_html.append(
            f'<div class="section"><div class="section-title">Experience</div>{"".join(entries)}</div>'
        )

    if spec.get("projects"):
        p_entries = []
        for proj in spec["projects"]:
            lis = "\n".join(f"<li>{fmt_bold(b)}</li>" for b in proj.get("bullets", []))
            stack_html = f' <span class="stack">| {esc(proj.get("stack"))}</span>' if proj.get("stack") else ""
            p_entries.append(
                f"""<div class="entry proj-entry">
                  <div class="entry-header">
                    <span class="proj-left"><span class="org">{esc(proj.get("name"))}</span>{stack_html}</span>
                    <span class="tag">{esc(proj.get("tag"))}</span>
                  </div>
                  <ul>{lis}</ul>
                </div>"""
            )
        sections_html.append(
            f'<div class="section"><div class="section-title">Projects</div>{"".join(p_entries)}</div>'
        )

    if spec.get("skills"):
        sk_lines = "\n".join(
            f'<div class="skill-line"><strong>{esc(sk.get("category"))}:</strong> {esc(sk.get("items"))}</div>'
            for sk in spec["skills"]
        )
        sections_html.append(
            f'<div class="section"><div class="section-title">Technical Skills</div>'
            f'<div class="skills-block">{sk_lines}</div></div>'
        )

    edu_raw = spec.get("education")
    if edu_raw:
        edu_list = edu_raw if isinstance(edu_raw, list) else [edu_raw]
        edu_entries = []
        for idx, ed in enumerate(edu_list):
            mb_style = ' style="margin-bottom:0;"' if idx == len(edu_list) - 1 else ""
            edu_entries.append(
                f"""<div class="entry"{mb_style}>
                  <div class="entry-header">
                    <span class="org">{esc(ed.get("school"))}</span>
                    <span class="date">{esc(ed.get("dates"))}</span>
                  </div>
                  <div class="entry-sub">
                    <span class="role">{esc(ed.get("degree"))}</span>
                    <span class="loc">{esc(ed.get("location"))}</span>
                  </div>
                </div>"""
            )
        sections_html.append(
            f'<div class="section"><div class="section-title">Education</div>{"".join(edu_entries)}</div>'
        )

    if spec.get("certifications"):
        cert_lines = "\n".join(f'<div class="skill-line">{fmt_bold(c)}</div>' for c in spec["certifications"])
        sections_html.append(
            f'<div class="section"><div class="section-title">Certifications</div>'
            f'<div class="skills-block">{cert_lines}</div></div>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{esc(spec.get("name"))} — {esc(spec.get("headline"))}</title>
<style>
  @page {{ size: {page_size}; margin: {pr["margin"]}; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Georgia", "Times New Roman", serif;
    color: #111111;
    font-size: {pr["font"]};
    line-height: {pr["lh"]};
    margin: 0; padding: 0;
  }}
  .header {{ text-align: center; margin-bottom: 6px; }}
  .name {{ font-size: 19pt; font-weight: 400; letter-spacing: 0.9px; margin: 0 0 2px 0; text-transform: uppercase; }}
  .headline {{ font-size: 1.04em; margin: 0 0 2px 0; color: #111111; }}
  .contact {{ font-size: 0.96em; color: #111111; }}
  .contact-link {{ color: inherit; text-decoration: none; }}
  .section {{ margin-top: {pr["secTop"]}; }}
  .section-title {{ font-size: 1.13em; font-weight: 700; border-bottom: 0.9px solid #111111; padding-bottom: 1.5px; margin: 0 0 4px 0; letter-spacing: 0.15px; }}
  .summary {{ margin: 0; text-align: left; }}
  .entry {{ margin-bottom: {pr["entryMb"]}; }}
  .proj-entry {{ margin-bottom: {pr["projMb"]}; }}
  .entry-header, .entry-sub {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }}
  .org {{ font-weight: 700; font-size: 1.02em; }}
  .date, .tag {{ font-weight: 700; font-size: 0.98em; white-space: nowrap; flex-shrink: 0; }}
  .role, .loc, .stack {{ font-style: italic; font-size: 0.98em; color: #1a1a1a; }}
  .loc {{ white-space: nowrap; flex-shrink: 0; }}
  .stack {{ font-weight: 400; }}
  ul {{ margin: 2px 0 0 0; padding-left: 15px; }}
  li {{ margin-bottom: {pr["liMb"]}; }}
  .skills-block {{ padding-left: 14px; }}
  .skill-line {{ margin-bottom: {pr["skMb"]}; }}
</style>
</head>
<body>
  <div class="header">
    <div class="name">{esc(spec.get("name"))}</div>
    <div class="headline">{esc(spec.get("headline"))}</div>
    <div class="contact">{fmt_contact(spec.get("contact"))}</div>
  </div>
  {"".join(sections_html)}
</body>
</html>"""


def render_pdf(spec_path: Path, out_pdf: Path, page_size: str = "Letter", verify_fill: bool = True) -> None:
    if not spec_path.exists():
        raise FileNotFoundError(f"Spec JSON not found: {spec_path}")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    temp_html = out_pdf.with_suffix(".tmp.html")

    pages = 99
    try:
        for pr in PRESETS:
            html_doc = build_html(spec, pr, page_size=page_size)
            temp_html.write_text(html_doc, encoding="utf-8")
            print_html_to_pdf(temp_html, out_pdf)
            pages = len(PdfReader(str(out_pdf)).pages)
            if pages <= 1:
                break
    finally:
        if temp_html.exists():
            temp_html.unlink()

    if verify_fill:
        ok, _, _, msg = check_pdf(out_pdf)
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {out_pdf.name}: {msg}")
        if not ok:
            raise RuntimeError(
                f"PDF failed 1-page / zero-bottom-gap verification ({msg}). "
                f"Adjust bullet count/density in {spec_path.name} and re-render."
            )

    size_kb = round(out_pdf.stat().st_size / 1024.0, 1)
    print(f"Generated 1-page full-fill ATS PDF ({pages} page, {size_kb} KB): {out_pdf}")


def main():
    parser = argparse.ArgumentParser(description="Render 1-page 95-97% full-fill ATS PDF from resume spec JSON")
    parser.add_argument("--spec", required=True, help="Path to input resume spec JSON")
    parser.add_argument("--out", required=True, help="Path to output PDF")
    parser.add_argument("--page-size", default="Letter", choices=["Letter", "A4"], help="Paper size (default: Letter)")
    parser.add_argument("--skip-fill-check", action="store_true", help="Skip strict bottom-gap check")
    args = parser.parse_args()

    try:
        render_pdf(Path(args.spec), Path(args.out), page_size=args.page_size, verify_fill=not args.skip_fill_check)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
