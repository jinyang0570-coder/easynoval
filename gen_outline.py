#!/usr/bin/env python3
"""Generate outline.md from seed + world + characters + mystery + craft."""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR
import config


def main():
    for f in ["seed.txt", "world.md", "characters.md", "MYSTERY.md", "CRAFT.md"]:
        if not (BASE_DIR / f).exists():
            print(f"ERROR: {f} not found")
            sys.exit(1)

    seed = (BASE_DIR / "seed.txt").read_text(encoding="utf-8")
    world = (BASE_DIR / "world.md").read_text(encoding="utf-8")
    characters = (BASE_DIR / "characters.md").read_text(encoding="utf-8")
    mystery = (BASE_DIR / "MYSTERY.md").read_text(encoding="utf-8")
    craft = (BASE_DIR / "CRAFT.md").read_text(encoding="utf-8")

    # Voice Part 2 only
    voice = (BASE_DIR / "voice.md").read_text(encoding="utf-8") if (BASE_DIR / "voice.md").exists() else ""
    voice_part2 = voice
    if voice:
        voice_lines = voice.split('\n')
        for i, line in enumerate(voice_lines):
            if 'Part 2' in line:
                voice_part2 = '\n'.join(voice_lines[i:])
                break

    # ── 从配置读取小说规模 ──────────────────────────────────────
    if config.NOVEL_SCALE:
        preset = config.NOVEL_SCALE_PRESETS[config.NOVEL_SCALE]
        target_chapters = preset["章数"]
        target_wpc = preset["每章字数"]
    else:
        target_chapters = config.CUSTOM_CHAPTERS or 100
        target_wpc = config.CUSTOM_WORDS_PER_CHAPTER or 5000

    prompt = f"""为这部中文网文构建完整章节大纲。目标约 {target_chapters} 章，每章约 {target_wpc} 字。

种子创意：
{seed}

核心谜题（仅作者可见——读者逐步发现）：
{mystery}

世界观：
{world}

角色设定：
{characters}

文风指引：
{voice_part2}

写作参考：
{craft}

大纲结构：

## 幕结构
第一幕(0-23%)、第二幕上(23-50%)、第二幕下(50-77%)、第三幕(77-100%)

## 逐章大纲
每章提供：
### 第N章：[标题]
- **视角：**（第三人称有限）
- **地点：**
- **节拍：**
- **进度 %：**
- **情感弧线：**
- **成败循环：**
- **场景节拍：**3-5 个具体场景
- **伏笔：**此处埋下的伏笔
- **回收：**此处回收的伏笔
- **角色进展：**

## 伏笔总账
表格追踪每个埋下的线索

全部用中文写作。
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.5,
                         system="你是一位深谙网文节奏的中文作家。你构建的大纲让作者可以直接照着写，无需临时构思结构。全部用中文写作。")
    print(result)
    
    # Save to temp file for gen_outline_part2.py
    tmp_path = Path("/tmp/outline_output.md")
    try:
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(result, encoding="utf-8")
    except Exception:
        # Fallback: save to project dir
        (BASE_DIR / ".outline_part1.md").write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
