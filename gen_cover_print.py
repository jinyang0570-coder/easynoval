#!/usr/bin/env python3
"""
Generate print-ready full-wrap cover (Lulu/KDP specs).
Requires Pillow (pip install Pillow).

Usage: python gen_cover_print.py
"""
import sys
from pathlib import Path

from api import BASE_DIR


def main():
    try:
        from PIL import Image
    except ImportError:
        print("ERROR: Pillow not installed. Run: pip install Pillow")
        sys.exit(1)

    print("Print-ready cover generation (Lulu/KDP specs)")
    print("Requires: cover art, page count for spine width calculation")
    print("Full implementation pending Pillow integration.")

    # Calculate spine width from manuscript
    manuscript = BASE_DIR / "manuscript.md"
    if manuscript.exists():
        words = len(manuscript.read_text(encoding="utf-8").split())
        pages = max(1, words // 350)  # ~350 words per page
        spine_mm = max(5, pages * 0.05)  # rough estimate
        print(f"Estimated pages: {pages}")
        print(f"Estimated spine width: {spine_mm:.1f}mm")


if __name__ == "__main__":
    main()
