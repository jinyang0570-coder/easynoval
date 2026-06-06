#!/usr/bin/env python3
"""
Rebuild outline.md from the actual chapters.
"""
import json
import re
from pathlib import Path

from api import call_llm, JUDGE_MODEL, BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"


def call_model(prompt, max_tokens=1500):
    text = call_llm(
        model=JUDGE_MODEL,
        system="You produce structured outline entries for novel chapters. "
               "Output valid JSON only.",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        max_tokens=max_tokens,
    )
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r'^```\w*\n?', '', text)
        text = re.sub(r'\n?```$', '', text)
    return json.loads(text)


def main():
    chapter_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))
    if not chapter_files:
        print("No chapter files found.")
        return

    entries = []

    for ch_file in chapter_files:
        ch = int(re.search(r'(\d+)', ch_file.stem).group(1))
        text = ch_file.read_text(encoding="utf-8")
        wc = len(text.split())
        title_line = text.strip().split('\n')[0].lstrip('# ').strip()

        prompt = f"""Analyze this chapter and produce a structured outline entry.

CHAPTER {ch}: "{title_line}" ({wc} words)

{text}

Return JSON with these fields:
- "title": the chapter title (string)
- "location": primary setting (string)
- "characters": list of characters (list of strings)
- "summary": 2-3 sentence summary (string)
- "beats": list of 3-5 key story beats (list of strings)
- "try_fail": "yes-but", "no-and", "yes-and", or "no-but" (string)
- "plants": foreshadowing planted (list of strings)
- "harvests": foreshadowing paid off (list of strings)
- "emotional_arc": one sentence (string)
- "chapter_question": the question left open (string)

JSON only, no other text."""

        data = call_model(prompt)
        data["num"] = ch
        data["words"] = wc
        entries.append(data)
        print(f"  {ch:2d}. {title_line} ({wc}w)")

    # Build outline
    lines = [
        "# Novel Title",
        "## Chapter Outline (reflecting actual novel as-written)",
        "",
        f"**{len(chapter_files)} chapters, {sum(e['words'] for e in entries):,} words**",
        "",
    ]

    for e in entries:
        lines.append(f"### Ch {e['num']}: {e['title']}")
        lines.append(f"**{e['words']} words** | **Location:** {e.get('location', 'N/A')}")
        lines.append(f"- **Characters:** {', '.join(e.get('characters', []))}")
        lines.append(f"- **Try-fail cycle:** {e.get('try_fail', 'N/A')}")
        lines.append(f"- **Emotional arc:** {e.get('emotional_arc', 'N/A')}")
        lines.append("")
        lines.append(f"**Summary:** {e.get('summary', 'N/A')}")
        lines.append("")
        lines.append("**Beats:**")
        for b in e.get("beats", []):
            lines.append(f"1. {b}")
        lines.append("")
        if e.get("plants"):
            lines.append("**Plants:**")
            for p in e["plants"]:
                lines.append(f"- {p}")
            lines.append("")
        if e.get("harvests"):
            lines.append("**Harvests:**")
            for h in e["harvests"]:
                lines.append(f"- {h}")
            lines.append("")
        lines.append(f"**Chapter question:** {e.get('chapter_question', 'N/A')}")
        lines.append("")
        lines.append("---")
        lines.append("")

    out = '\n'.join(lines)
    (BASE_DIR / "outline.md").write_text(out, encoding="utf-8")
    print(f"\nSaved outline.md ({len(out.split())} words)")


if __name__ == "__main__":
    main()
