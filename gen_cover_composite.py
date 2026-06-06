#!/usr/bin/env python3
"""
Composite cover art with text overlay.
Requires Pillow (pip install Pillow).

Usage: python gen_cover_composite.py
"""
import sys
from pathlib import Path

from api import BASE_DIR

ART_DIR = BASE_DIR / "art"


def main():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("ERROR: Pillow not installed. Run: pip install Pillow")
        sys.exit(1)

    # Look for cover art
    cover_candidates = list(ART_DIR.glob("cover.*")) if ART_DIR.exists() else []
    if not cover_candidates:
        print("No cover art found in art/ directory.")
        print("Generate art first with gen_art.py or place cover.* in art/")
        sys.exit(1)

    cover_path = cover_candidates[0]
    print(f"Using cover: {cover_path}")

    # Get novel title
    title = "Untitled"
    outline = BASE_DIR / "outline.md"
    if outline.exists():
        title = outline.read_text(encoding="utf-8").split("\n")[0].lstrip("# ").strip()

    print(f"Title: {title}")
    print("Composite output would be saved to art/cover_composite.png")
    print("(Full implementation requires Pillow and specific dimensions)")


if __name__ == "__main__":
    main()
