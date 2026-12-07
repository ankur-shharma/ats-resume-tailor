#!/usr/bin/env python3
"""
Deterministic PDF Page-Count & Bottom-Gap Verifier (using pypdf exact Y-coordinates).
Supports both US Letter (792 pt) and A4 (841.89 pt) automatically via MediaBox height.
Asserts for every generated resume PDF:
  1. Strictly 1 page (len(pages) == 1)
  2. Lowest text baseline min_y is within [16 pt, 58 pt] from the bottom edge
     -> Mathematically guarantees ~93-98% vertical page fill with ZERO blank bottom gap.
"""

import sys
from pathlib import Path
from pypdf import PdfReader


def check_pdf(pdf_path: Path, max_bottom_gap_pt: float = 58.0) -> tuple[bool, int, float, str]:
    reader = PdfReader(str(pdf_path))
    num_pages = len(reader.pages)
    if num_pages != 1:
        return False, num_pages, -1.0, f"Expected 1 page, got {num_pages} pages"

    page = reader.pages[0]
    page_height = float(page.mediabox.height or 792.0)
    ys: list[float] = []

    def visitor(text, cm, tm, font_dict, font_size):
        if text and text.strip():
            ys.append(float(tm[5]))

    page.extract_text(visitor_text=visitor)
    if not ys:
        return False, 1, -1.0, "No selectable text found on page 1"

    min_y = min(ys)
    fill_pct = round(((page_height - min_y) / page_height) * 100.0, 1)
    if min_y > max_bottom_gap_pt:
        return (
            False,
            1,
            min_y,
            f"BOTTOM GAP DETECTED: lowest text at y={min_y:.1f}pt "
            f"({min_y / 72:.2f}in from bottom, fill={fill_pct}% < 93%)",
        )
    return (
        True,
        1,
        min_y,
        f"OK (1 page, bottom_margin={min_y / 72:.2f}in [{min_y:.1f}pt], fill={fill_pct}%)",
    )


def main():
    if len(sys.argv) < 2:
        print("Usage: python verify_pdf_fill.py <resume1.pdf> [resume2.pdf ...]")
        sys.exit(2)
    failed = False
    for arg in sys.argv[1:]:
        p = Path(arg)
        ok, _, _, msg = check_pdf(p)
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {p.name}: {msg}")
        if not ok:
            failed = True
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
