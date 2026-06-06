#!/usr/bin/env python3
"""
Art pipeline: style definition, curation, generation via fal.ai.
Note: This script requires a FAL_KEY in .env for image generation.

Usage:
  python gen_art.py style       # define visual style
  python gen_art.py cover       # generate cover art
  python gen_art.py chapters    # generate chapter ornaments
"""
import json
import os
import sys
from pathlib import Path

from api import call_writer, BASE_DIR

FAL_KEY = os.environ.get("FAL_KEY", "")
ART_DIR = BASE_DIR / "art"
STYLE_FILE = ART_DIR / "visual_style.json"


def cmd_style():
    world = (BASE_DIR / "world.md").read_text(encoding="utf-8")[:5000] if (BASE_DIR / "world.md").exists() else ""
    voice = (BASE_DIR / "voice.md").read_text(encoding="utf-8")[:3000] if (BASE_DIR / "voice.md").exists() else ""
    title = "Unknown"
    outline = BASE_DIR / "outline.md"
    if outline.exists():
        title = outline.read_text(encoding="utf-8").split("\n")[0].lstrip("# ").strip()

    prompt = f"""You are an art director designing the visual identity for a fantasy novel.

NOVEL TITLE: {title}

WORLD DESCRIPTION (excerpts):
{world}

VOICE/TONE:
{voice}

Define a VISUAL STYLE for all art in this novel. Output valid JSON:
{{
  "art_style": "one sentence describing illustration style",
  "color_palette": "5-7 specific colors",
  "texture": "dominant visual texture",
  "mood": "visual mood",
  "reference_artists": "2-3 real artists whose style approximates this",
  "cover_concept": "specific cover image concept"
}}
"""

    result = call_writer(prompt, max_tokens=2000, temperature=0.7,
                         system="You are an art director for fantasy fiction.")
    result = result.strip()
    if result.startswith("```"):
        import re
        result = re.sub(r'^```\w*\n?', '', result)
        result = re.sub(r'\n?```$', '', result)

    ART_DIR.mkdir(parents=True, exist_ok=True)
    try:
        style = json.loads(result)
        STYLE_FILE.write_text(json.dumps(style, indent=2, encoding="utf-8"))
        print(f"Visual style saved to {STYLE_FILE}")
        print(json.dumps(style, indent=2))
    except json.JSONDecodeError:
        print("Failed to parse style JSON. Raw output:")
        print(result)


def cmd_cover():
    if not FAL_KEY:
        print("ERROR: FAL_KEY not set in .env. Cannot generate art.")
        sys.exit(1)

    if not STYLE_FILE.exists():
        print("ERROR: Run 'python gen_art.py style' first.")
        sys.exit(1)

    style = json.loads(STYLE_FILE.read_text(encoding="utf-8"))
    print(f"Cover generation would use fal.ai with style: {style['art_style']}")
    print("(fal.ai integration requires FAL_KEY and the fal-client library)")


def cmd_chapters():
    if not STYLE_FILE.exists():
        print("ERROR: Run 'python gen_art.py style' first.")
        sys.exit(1)

    style = json.loads(STYLE_FILE.read_text(encoding="utf-8"))
    print(f"Chapter ornament generation would use fal.ai with style: {style['art_style']}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python gen_art.py [style|cover|chapters|all]")
        sys.exit(1)

    command = sys.argv[1]
    if command == "style":
        cmd_style()
    elif command == "cover":
        cmd_cover()
    elif command == "chapters":
        cmd_chapters()
    elif command == "all":
        cmd_style()
        cmd_cover()
        cmd_chapters()
    else:
        print(f"Unknown command: {command}")


if __name__ == "__main__":
    main()
