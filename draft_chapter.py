#!/usr/bin/env python3
"""
Draft a single chapter using the writer model.
Usage: python draft_chapter.py 1
"""
import re
import sys
from pathlib import Path

from api import call_writer, BASE_DIR
import config

CHAPTERS_DIR = BASE_DIR / "chapters"


def load_file(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def extract_chapter_outline(outline_text, chapter_num):
    """Extract a specific chapter's outline entry."""
    pattern = rf'### Ch {chapter_num}:.*?(?=### Ch {chapter_num + 1}:|## Foreshadowing|## Act|$)'
    match = re.search(pattern, outline_text, re.DOTALL)
    return match.group(0).strip() if match else "(not found)"


def extract_next_chapter_outline(outline_text, chapter_num):
    """Extract the next chapter's outline (just first few lines for continuity)."""
    next_entry = extract_chapter_outline(outline_text, chapter_num + 1)
    if next_entry == "(not found)":
        return "(final chapter)"
    lines = next_entry.split('\n')[:10]
    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: python draft_chapter.py <chapter_number>")
        sys.exit(1)

    chapter_num = int(sys.argv[1])

    # Load all context
    voice = load_file(BASE_DIR / "voice.md")
    world = load_file(BASE_DIR / "world.md")
    characters = load_file(BASE_DIR / "characters.md")
    outline = load_file(BASE_DIR / "outline.md")

    # Chapter-specific context
    chapter_outline = extract_chapter_outline(outline, chapter_num)
    next_chapter = extract_next_chapter_outline(outline, chapter_num)

    # Previous chapter (if exists)
    prev_path = CHAPTERS_DIR / f"ch_{chapter_num - 1:02d}.md"
    if prev_path.exists():
        prev_text = prev_path.read_text(encoding="utf-8")
        prev_tail = prev_text[-2000:] if len(prev_text) > 2000 else prev_text
    else:
        prev_tail = "(first chapter -- no previous)"

    # ── 从配置读取每章字数 ──────────────────────────────────────
    if config.NOVEL_SCALE:
        preset = config.NOVEL_SCALE_PRESETS[config.NOVEL_SCALE]
        words_target = preset["每章字数"]
    else:
        words_target = config.CUSTOM_WORDS_PER_CHAPTER or 5000

    prompt = f"""写第 {chapter_num} 章。

文风定义（严格遵循）：
{voice}

本章大纲（覆盖每个节拍）：
{chapter_outline}

下一章大纲（保持连贯）：
{next_chapter}

上一章结尾（从此处续写）：
{prev_tail}

世界观设定（参考世界构建细节）：
{world}

角色设定（参考说话方式和行为模式）：
{characters}

写作要求：
1. 写出完整的章节。目标 ~{words_target} 字。不要截断。
2. 开头必须写 "# 第X章" 作为章节标题（X为阿拉伯或中文数字）。
3. 第三人称有限视角，锁定在视角角色。
4. 按顺序打出大纲中所有编号节拍。
5. 埋下所有"伏笔"列表中提到的元素。
6. 展示感官细节：视角角色听到、闻到、感觉到什么。
7. 对话遵循 characters.md 中定义的说话方式。
8. 避免 voice.md 中禁止的表达。
9. 变化句子长度。短句制造冲击力，长句营造氛围。
10. 比喻来自角色的经验范围。
11. 信任读者。不要解释场景的含义。
12. 从场景开始，不要以说明开头。以某个时刻结束，不要总结。
13. 全部用中文写作。

现在写出完整的章节。从头到尾。
"""

    print(f"Drafting Chapter {chapter_num}...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.8,
                         system="你是一位中文网文作家，正在写一部规则怪谈类小说的章节。"
                                 "你用第三人称有限视角、中文写作。"
                                 "严格遵循大纲中的每个节拍。"
                                 "避免 AI 味表达（不要用'一股X感'、'他忍不住'等）。"
                                 "你的文笔具体、感性强、有沉浸感。"
                                 "写出完整的章节——不要截断。")

    # Save
    out_path = CHAPTERS_DIR / f"ch_{chapter_num:02d}.md"
    CHAPTERS_DIR.mkdir(exist_ok=True)

    # Ensure chapter starts with a heading
    result = result.strip()
    heading = f"# 第{chapter_num}章"
    if not result.startswith("# "):
        result = heading + "\n\n" + result
    elif not result.startswith(heading):
        # Has some heading but wrong number - fix it
        lines = result.split("\n")
        lines[0] = heading
        result = "\n".join(lines)

    out_path.write_text(result, encoding="utf-8")
    print(f"Saved to {out_path}", file=sys.stderr)
    print(f"Word count: {len(result.split())}", file=sys.stderr)
    print(result)


if __name__ == "__main__":
    main()
