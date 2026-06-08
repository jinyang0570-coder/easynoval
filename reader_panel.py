#!/usr/bin/env python3
"""
4-reader panel for full-arc novel evaluation.
Each reader has a distinct persona. Disagreements = editorial decisions.

Usage: python reader_panel.py
"""
import json
import re
import sys
from pathlib import Path
from datetime import datetime

from api import call_llm, JUDGE_MODEL, BASE_DIR

READERS = {
    "editor": {
        "name": "编辑",
        "system": "你是一家大型出版社的资深小说编辑。"
                   "你编辑过 200+ 部小说。你在意文本质感、潜台词、"
                   "句子层面的技巧，以及文风是否一致且经得起推敲。"
                   "只用有效 JSON 回复。",
    },
    "genre_reader": {
        "name": "类型读者",
        "system": "你是一位狂热的幻想小说读者，每年读 50+ 部小说。"
                   "你在意节奏、悬念、世界观的回报，以及是否想翻下一页。"
                   "只用有效 JSON 回复。",
    },
    "writer": {
        "name": "作家",
        "system": "你是一位出版过 5 部小说的奇幻作家。"
                   "你以工匠的眼光阅读。你注意结构、节拍、"
                   "伏笔和角色弧光。只用有效 JSON 回复。",
    },
    "first_reader": {
        "name": "普通读者",
        "system": "你是一位有思考力的普通读者。你为体验而读。"
                   "你注意到自己被感动、无聊或困惑的时刻。"
                   "你的反馈是感性的、诚实的。只用有效 JSON 回复。",
    },
}

READER_PROMPT = """你刚刚以摘要形式读完了一部完整的中文网文。
摘要包含每章的事件、开头和结尾段落，以及关键对话。

{arc_summary}

现在回答关于整部小说的以下问题。要具体。
尽量引用原文。指出具体的章节号。

用 JSON 格式回复：
{{
  "momentum_loss": "故事在哪里失去节奏？指出具体的章节。",
  "earned_ending": "结局是否有说服力？",
  "cut_candidate": "如果要缩短 10%，先砍哪一章？",
  "missing_scene": "小说需要但缺少的场景是什么？",
  "thinnest_character": "哪个角色最单薄？",
  "best_scene": "最好的一场戏是什么？",
  "worst_scene": "最弱的一场戏是什么？",
  "would_recommend": "你会推荐这部小说吗？给谁？",
  "haunts_you": "有没有一句话或一个时刻让你久久难忘？",
  "next_book": "你会读这位作者的下一本书吗？"
}}
"""


def call_reader(reader_key, arc_summary):
    reader = READERS[reader_key]
    prompt = READER_PROMPT.format(arc_summary=arc_summary)

    raw = call_llm(
        model=JUDGE_MODEL,
        system=reader["system"],
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=4000,
    )

    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r'^```\w*\n?', '', raw)
        raw = re.sub(r'\n?```$', '', raw)
    start = raw.find('{')
    if start >= 0:
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(raw)):
            c = raw[i]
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
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    return json.loads(raw[start:i+1], strict=False)
    return json.loads(raw, strict=False)


def find_disagreements(results):
    disagreements = []
    for question in ["momentum_loss", "cut_candidate", "thinnest_character", "worst_scene"]:
        answers = {k: v.get(question, "") for k, v in results.items()}
        chapters_mentioned = {}
        for reader, answer in answers.items():
            chs = set(re.findall(r'Ch(?:apter)?\s*(\d+)', answer, re.IGNORECASE))
            chapters_mentioned[reader] = chs

        all_chs = set()
        for chs in chapters_mentioned.values():
            all_chs.update(chs)

        for ch in all_chs:
            flagged_by = [r for r, chs in chapters_mentioned.items() if ch in chs]
            not_flagged = [r for r, chs in chapters_mentioned.items() if ch not in chs]
            if flagged_by and not_flagged:
                disagreements.append({
                    "question": question,
                    "chapter": int(ch),
                    "flagged_by": flagged_by,
                    "not_flagged": not_flagged,
                    "details": {r: answers[r][:200] for r in flagged_by},
                })
    return disagreements


def main():
    arc_path = BASE_DIR / "arc_summary.md"
    if not arc_path.exists():
        print("ERROR: arc_summary.md not found. Run build_arc_summary.py first.")
        sys.exit(1)

    arc_summary = arc_path.read_text(encoding="utf-8")

    results = {}
    for reader_key, reader_info in READERS.items():
        print(f"\n{'='*50}")
        print(f"READING: {reader_info['name']}")
        print(f"{'='*50}")

        try:
            result = call_reader(reader_key, arc_summary)
            results[reader_key] = result
            print(f"  Momentum loss: {result.get('momentum_loss', '')[:150]}...")
            print(f"  Best scene: {result.get('best_scene', '')[:150]}...")
        except Exception as e:
            print(f"  ERROR: {e}")

    disagreements = find_disagreements(results)

    # Print summary
    print(f"\n{'='*60}")
    print("READER PANEL RESULTS")
    print(f"{'='*60}")

    for question in ["momentum_loss", "earned_ending", "cut_candidate",
                      "thinnest_character", "best_scene", "worst_scene",
                      "would_recommend", "haunts_you", "next_book"]:
        print(f"\n--- {question.upper()} ---")
        for reader_key in READERS:
            if reader_key in results:
                answer = results[reader_key].get(question, "N/A")
                print(f"  [{READERS[reader_key]['name']}]: {answer[:300]}")

    if disagreements:
        print(f"\n{'='*60}")
        print("DISAGREEMENTS (editorial decisions needed)")
        print(f"{'='*60}")
        for d in disagreements:
            print(f"\n  {d['question']} -- Ch {d['chapter']}")
            print(f"    Flagged by: {', '.join(d['flagged_by'])}")
            print(f"    Not flagged: {', '.join(d['not_flagged'])}")

    # Save
    output = {
        "readers": results,
        "disagreements": disagreements,
        "timestamp": datetime.now().isoformat(),
    }
    out_path = BASE_DIR / "edit_logs" / "reader_panel.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
