#!/usr/bin/env python3
"""
Adversarial editing pass: ask the judge to identify cuts from each chapter.

Usage: python adversarial_edit.py 1        # single chapter
       python adversarial_edit.py all      # all chapters
"""
import sys
import json
from pathlib import Path

from api import call_judge, BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"
EDIT_LOG_DIR = BASE_DIR / "edit_logs"
EDIT_LOG_DIR.mkdir(exist_ok=True)


EDIT_PROMPT = """你正在编辑一部中文网文的章节。你的任务是找出需要
删除或重写的部分，让章节更紧凑、更锐利、更有活力。

章节原文（{word_count} 字）：
{chapter_text}

你的任务：
1. 找出 10-20 处应该删除或重写的具体段落。
   对每处引用原文（至少 10 个字），解释原因，并分类。

2. 将每处修改分类为：
   - 赘肉：没有增加任何价值
   - 冗余：重复已经展示过的内容
   - 过度解释：叙述者解释场景已经表明的东西
   - 套话：任何小说都能用的通用描写
   - 告诉：直接说出情绪而非展示
   - 结构性问题：破坏节奏

3. 对于需要重写的部分，提供具体的修改方案。

用 JSON 格式回复：
{{
  "cuts": [
    {{
      "quote": "原文（10字以上）",
      "type": "赘肉|冗余|过度解释|套话|告诉|结构性问题",
      "reason": "为什么要删",
      "action": "删除或重写",
      "rewrite": "替换文本或null"
    }}
  ],
  "total_cuttable_words": N,
  "tightest_passage": "最好的2-3句话",
  "loosest_passage": "最差的2-3句话",
  "overall_fat_percentage": N,
  "one_sentence_verdict": "哪里好哪里拖后腿"
}}
"""


def parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r'^```\w*\n?', '', text)
        text = re.sub(r'\n?```$', '', text)
    start = text.find('{')
    if start == -1:
        start = text.find('[')
    if start == -1:
        raise ValueError("No JSON found")
    try:
        return json.loads(text[start:], strict=False)
    except json.JSONDecodeError:
        import re as _re
        depth = 0
        in_string = False
        escape = False
        open_char = text[start]
        close_char = '}' if open_char == '{' else ']'
        for i in range(start, len(text)):
            c = text[i]
            if escape:
                escape = False
                continue
            if c == '\\' and in_string:
                escape = True
                continue
            if c == '"' and not escape:
                in_string = not in_string
                continue
            if in_string:
                continue
            if c == open_char:
                depth += 1
            elif c == close_char:
                depth -= 1
                if depth == 0:
                    return json.loads(text[start:i+1], strict=False)
        return json.loads(text[start:], strict=False)


def edit_chapter(ch_num):
    ch_path = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
    if not ch_path.exists():
        print(f"  ERROR: {ch_path.name} not found")
        return None, 0
    text = ch_path.read_text(encoding="utf-8")
    word_count = len(text.split())

    prompt = EDIT_PROMPT.format(chapter_text=text, word_count=word_count)
    raw = call_judge(prompt, max_tokens=8000,
                     system="You are a ruthless literary editor. You cut fat from prose. "
                            "You quote exactly from the text. You never invent or paraphrase. "
                            "Always respond with valid JSON.")
    result = parse_json(raw)

    # Save log
    log_path = EDIT_LOG_DIR / f"ch{ch_num:02d}_cuts.json"
    with open(log_path, "w") as f:
        json.dump(result, f, indent=2)

    return result, word_count


def main():
    if len(sys.argv) < 2:
        print("Usage: python adversarial_edit.py <chapter_num|all>")
        sys.exit(1)

    if sys.argv[1] == "all":
        chapters = sorted(
            int(p.stem.split('_')[1])
            for p in CHAPTERS_DIR.glob("ch_*.md")
        )
    else:
        chapters = [int(sys.argv[1])]

    for ch in chapters:
        print(f"\n{'='*50}")
        print(f"EDITING CH {ch}")
        print(f"{'='*50}")

        try:
            result, wc = edit_chapter(ch)
        except Exception as e:
            print(f"  ERROR: {e}")
            continue

        if result is None:
            continue

        cuts = result.get("cuts", [])
        cuttable = result.get("total_cuttable_words", 0)
        fat_pct = result.get("overall_fat_percentage", 0)
        verdict = result.get("one_sentence_verdict", "")

        type_counts = {}
        for c in cuts:
            t = c.get("type", "?")
            type_counts[t] = type_counts.get(t, 0) + 1

        print(f"  Words: {wc}")
        print(f"  Cuts found: {len(cuts)}")
        print(f"  Cuttable words: ~{cuttable} ({fat_pct}% fat)")
        print(f"  By type: {type_counts}")
        print(f"  Verdict: {verdict}")


if __name__ == "__main__":
    import re  # used in parse_json
    main()
