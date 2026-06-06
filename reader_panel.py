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
        "name": "The Editor",
        "system": "You are a senior fiction editor at a major publishing house. "
                   "You've edited 200+ novels. You care about prose texture, subtext, "
                   "sentence-level craft, and whether the voice is consistent and earned. "
                   "You respond with valid JSON only.",
    },
    "genre_reader": {
        "name": "The Genre Reader",
        "system": "You are an avid fantasy reader who reads 50+ novels a year. "
                   "You care about pacing, mystery, worldbuilding payoff, and whether "
                   "you want to keep turning pages. You respond with valid JSON only.",
    },
    "writer": {
        "name": "The Writer",
        "system": "You are a published fantasy author with 5 novels. "
                   "You read as a craftsperson. You notice structure, beats, "
                   "foreshadowing, and character arcs. You respond with valid JSON only.",
    },
    "first_reader": {
        "name": "The First Reader",
        "system": "You are a thoughtful general reader. You read for the experience. "
                   "You notice when you're moved, bored, confused. Your feedback is "
                   "emotional and honest. You respond with valid JSON only.",
    },
}

READER_PROMPT = """You have just read a complete fantasy novel in summary form.
The summaries include chapter-by-chapter events, opening and closing passages
from each chapter, and key dialogue.

{arc_summary}

Now answer these questions about the NOVEL AS A WHOLE. Be specific.
Quote passages when you can. Name chapter numbers.

Respond with JSON:
{{
  "momentum_loss": "Where does the story lose momentum? Name specific chapters.",
  "earned_ending": "Does the ending feel earned?",
  "cut_candidate": "Which chapter would you cut first if 10% shorter?",
  "missing_scene": "Is there a scene the novel needs but doesn't have?",
  "thinnest_character": "Which character feels thinnest?",
  "best_scene": "What's the single best scene?",
  "worst_scene": "What's the weakest scene?",
  "would_recommend": "Would you recommend this novel? To whom?",
  "haunts_you": "Is there a line or moment that stays with you?",
  "next_book": "Would you read the author's next book?"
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
