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

    prompt = f"""你是一位为中文网文设计视觉形象的艺术总监。

小说名称：{title}

世界观描述（节选）：
{world}

文风/基调：
{voice}

定义这部小说的整体视觉风格。用有效 JSON 输出：
{{
  "art_style": "一句话描述插画风格",
  "color_palette": "5-7 种具体颜色",
  "texture": "主导视觉质感",
  "mood": "视觉氛围",
  "reference_artists": "2-3 位风格接近的艺术家",
  "cover_concept": "具体的封面图像概念"
}}
"""

    result = call_writer(prompt, max_tokens=2000, temperature=0.7,
                         system="你是一位中文网文的艺术总监。")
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
