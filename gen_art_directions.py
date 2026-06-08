#!/usr/bin/env python3
"""
Generate art directions for cover or chapter illustrations.

Usage:
  python gen_art_directions.py cover     # 6 cover directions
  python gen_art_directions.py chapter   # 6 chapter ornament directions
"""
import json
import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def generate_directions(art_type, style, n, world):
    prompt = f"""为一部中文网文生成 {n} 个不同的美术方向。

美术类型：{art_type}
视觉风格：{json.dumps(style)}
世界观背景：{world[:2000]}

每个方向需提供：
1. 一句话概念
2. 媒介/技法
3. 详细的图像提示词（50-100 字）

用 JSON 列表回复：
[{{"direction": "方向名称", "concept": "概念", "medium": "媒介", "prompt": "提示词"}}]
"""

    result = call_writer(prompt, max_tokens=3000, temperature=0.9,
                         system="你是一位中文网文的艺术总监。"
                                "你生成具体、有视觉感染力、能唤起氛围的美术方向。")
    result = result.strip()
    if result.startswith("```"):
        result = re.sub(r'^```\w*\n?', '', result)
        result = re.sub(r'\n?```$', '', result)
    return json.loads(result)


def main():
    import re as _re
    global re
    re = _re

    style_file = BASE_DIR / "art" / "visual_style.json"
    if not style_file.exists():
        print("ERROR: art/visual_style.json not found. Run gen_art.py style first.")
        sys.exit(1)

    style = json.loads(style_file.read_text(encoding="utf-8"))
    art_type = sys.argv[1] if len(sys.argv) > 1 else "cover"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6

    world = ""
    if (BASE_DIR / "world.md").exists():
        world = (BASE_DIR / "world.md").read_text(encoding="utf-8")[:3000]

    directions = generate_directions(art_type, style, n, world)
    for i, d in enumerate(directions, 1):
        print(f"\n--- Direction {i}: {d['direction'].upper()} ---")
        print(f"  Concept: {d['concept']}")
        print(f"  Medium:  {d['medium']}")
        print(f"  Prompt:  {d['prompt'][:150]}...")


if __name__ == "__main__":
    main()
