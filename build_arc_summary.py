#!/usr/bin/env python3
"""
Build a condensed arc summary for full-novel evaluation.
For each chapter: first 150 words, last 150 words, plus dialogue.
"""
import re
from pathlib import Path

from api import call_writer, BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"


def extract_key_passages(text):
    words = text.split()
    opening = ' '.join(words[:150])
    closing = ' '.join(words[-150:])
    dialogue = re.findall(r'["""]([^"""]{20,})["""]', text)
    dialogue.sort(key=len, reverse=True)
    top_dialogue = dialogue[:3]
    return opening, closing, top_dialogue


def main():
    chapter_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))
    if not chapter_files:
        print("No chapter files found.")
        return

    summaries = []
    for ch_file in chapter_files:
        ch = int(re.search(r'(\d+)', ch_file.stem).group(1))
        text = ch_file.read_text(encoding="utf-8")
        wc = len(text.split())
        opening, closing, dialogue = extract_key_passages(text)

        summary = call_writer(
            f"Summarize this chapter in exactly 3 sentences. What happens, what changes, "
            f"what question is left open.\n\nCHAPTER {ch}:\n{text}",
            max_tokens=200, temperature=0.1,
            system="You summarize novel chapters precisely. State what HAPPENS, what CHANGES, "
                   "and what QUESTIONS are left open. No evaluation."
        )

        entry = f"""### Chapter {ch} ({wc} words)
**Summary:** {summary}

**Opening:** {opening}...

**Closing:** ...{closing}

**Key dialogue:**
"""
        for d in dialogue:
            entry += f'> "{d}"\n\n'

        summaries.append(entry)
        print(f"Ch {ch}: summarized ({wc}w)")

    total_wc = sum(len(f.read_text(encoding="utf-8").split()) for f in chapter_files)
    full = f"""# Novel Arc Summary
## Full-Arc Summary for Reader Panel

Total novel: {total_wc:,} words across {len(chapter_files)} chapters.

---

"""
    full += '\n---\n\n'.join(summaries)

    out_path = BASE_DIR / "arc_summary.md"
    out_path.write_text(full, encoding="utf-8")
    print(f"\nSaved to {out_path} ({len(full.split())} words)")


if __name__ == "__main__":
    main()
