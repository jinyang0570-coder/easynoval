#!/usr/bin/env python3
"""
One-shot world.md generator for foundation phase.
Reads seed.txt + voice.md, calls the writer model, outputs world.md content.
"""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    seed_path = BASE_DIR / "seed.txt"
    voice_path = BASE_DIR / "voice.md"
    craft_path = BASE_DIR / "CRAFT.md"

    if not seed_path.exists():
        print("ERROR: seed.txt not found. Run seed.py first.")
        sys.exit(1)

    seed = seed_path.read_text(encoding="utf-8")
    voice = voice_path.read_text(encoding="utf-8") if voice_path.exists() else ""
    craft = craft_path.read_text(encoding="utf-8") if craft_path.exists() else ""

    # Extract voice Part 2 only (the novel-specific voice)
    voice_part2 = voice
    if voice:
        voice_lines = voice.split('\n')
        for i, line in enumerate(voice_lines):
            if 'Part 2' in line:
                voice_part2 = '\n'.join(voice_lines[i:])
                break

    prompt = f"""构建一个完整的中文网文世界观设定集。这是 WORLD.MD 文件——
这个世界中一切存在的权威参考。作者应能仅凭此文档解决所有设定问题。

种子创意：
{seed}

文风指引：
{voice_part2}

写作要求：
- 超自然系统必须有明确的规则、代价和限制
- 限制 >= 能力（Sanderson 第二定律）
- 设定要对社会、经济、法律、宗教产生可追溯的影响
- 历史必须创造推动剧情的当下张力
- 地理必须具体、有感官细节

文档结构：

## 宇宙观与历史
## 核心设定
### 硬规则（绝不能违反）
### 软规则（可协商）
## 地理
## 势力与政治
## 文化细节
## 内部一致性规则

重要：
- 全部用中文写作
- 要具体，不要空洞
- 每个规则都要写明代价或限制
- 每节包含 2-3 个未解释的事实，暗示更深层的系统
- 设定之间要相互关联
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.7,
                         system="你是一位中文网文世界观架构师。你擅长构建具体、相互关联的世界设定。"
                                 "每个规则都有代价，每个文化细节都有历史根源。全部用中文写作。")
    print(result)


if __name__ == "__main__":
    main()
