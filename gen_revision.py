#!/usr/bin/env python3
"""
Revision chapter generator. Rewrites a chapter from a specific revision brief.
Usage: python gen_revision.py <chapter_num> <brief_file>
"""
import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    if len(sys.argv) < 3:
        print("Usage: python gen_revision.py <chapter_num> <brief_file>")
        sys.exit(1)

    ch_num = int(sys.argv[1])
    brief_file = sys.argv[2]

    voice = (BASE_DIR / "voice.md").read_text(encoding="utf-8")
    characters = (BASE_DIR / "characters.md").read_text(encoding="utf-8") if (BASE_DIR / "characters.md").exists() else ""
    world = (BASE_DIR / "world.md").read_text(encoding="utf-8") if (BASE_DIR / "world.md").exists() else ""
    brief = Path(brief_file).read_text(encoding="utf-8")

    # Load adjacent chapters for continuity
    prev_path = BASE_DIR / "chapters" / f"ch_{ch_num - 1:02d}.md"
    next_path = BASE_DIR / "chapters" / f"ch_{ch_num + 1:02d}.md"
    prev_tail = prev_path.read_text(encoding="utf-8")[-2000:] if prev_path.exists() else "(first chapter)"
    next_head = next_path.read_text(encoding="utf-8")[:1500] if next_path.exists() else "(last chapter)"

    # Load old version if exists
    old_path = BASE_DIR / "chapters" / f"ch_{ch_num:02d}.md"
    old_text = old_path.read_text(encoding="utf-8") if old_path.exists() else "(no existing draft)"

    prompt = f"""重写第 {ch_num} 章。

修改要求（严格遵循）：
{brief}

文风定义：
{voice}

角色设定：
{characters}

世界观设定：
{world}

上一章结尾（保持连贯）：
{prev_tail}

下一章开头（结尾要能衔接）：
{next_head}

现有草稿（作为素材——保留好的，删除差的）：
{old_text}

反模式规则：
- 禁止三联感官列表（X. Y. Z.）
- "他没有[动词]"句式最多一次
- 禁止"他想着[X]"结构
- "像[X]那样[Y]"最多两次
- 叙事中禁止"不是X，而是Y"公式
- 展示之后不要过度解释
- 最多 2 处分节
- 至少有一个真正让人意外的时刻
- 70%+ 在场景中（对话和行动，而非概述）
- 对话要像人说的话，不要像书面语

现在写出完整的修改后章节。"""

    print(f"正在重写第 {ch_num} 章...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.8,
                         system="你是一位中文网文作家，正在根据修改要求重写小说章节。"
                                 "你严格遵循修改要求。你保持文风、世界和角色的一致性。"
                                 "你写出完整的章节。不要截断或概括。")

    out_path = BASE_DIR / "chapters" / f"ch_{ch_num:02d}.md"
    out_path.write_text(result, encoding="utf-8")
    print(f"Saved to {out_path}", file=sys.stderr)
    print(f"Word count: {len(result.split())}", file=sys.stderr)


if __name__ == "__main__":
    main()
