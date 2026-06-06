#!/usr/bin/env python3
"""
Parse novel chapters into speaker-attributed audiobook scripts.

Usage:
  python gen_audiobook_script.py           # All chapters
  python gen_audiobook_script.py 1         # Single chapter
  python gen_audiobook_script.py 1 5       # Range of chapters
"""
import json
import re
import sys
from pathlib import Path

from api import call_writer, BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"

PARSE_PROMPT = """Parse this chapter into speaker-attributed segments for audiobook production.

CHAPTER {ch_num}: "{title}" ({wc} words)

{text}

Return a JSON array of segments:
[
  {{"speaker": "NARRATOR or character name", "text": "dialogue or narration line", "emotion": "emotional delivery tag"}}
]

Rules:
- Narration is NARRATOR
- Dialogue gets the character's exact name
- [whisper] [shout] [pause] tags for delivery
- One segment per paragraph/dialogue line
- Narrator segments should be 2-4 sentences each

JSON only, no other text."""


def call_claude(prompt, max_tokens=8000):
    result = call_writer(prompt, max_tokens=max_tokens, temperature=0.5,
                         system="You parse novel chapters into speaker-attributed scripts. "
                                "Output valid JSON arrays only.")
    result = result.strip()
    if result.startswith("```"):
        result = re.sub(r'^```\w*\n?', '', result)
        result = re.sub(r'\n?```$', '', result)
    return result


def parse_chapter(ch_num):
    ch_path = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
    if not ch_path.exists():
        print(f"  ERROR: chapter {ch_num} not found")
        return None

    text = ch_path.read_text(encoding="utf-8")
    wc = len(text.split())
    title = text.split('\n')[0].lstrip('# ').strip()

    print(f"  Ch {ch_num}: parsing '{title}' ({wc}w)...", end="", flush=True)
    result = call_claude(PARSE_PROMPT.format(ch_num=ch_num, title=title, wc=wc, text=text))

    # Extract JSON
    result = result.strip()
    if result.startswith("```"):
        result = re.sub(r'^```\w*\n?', '', result)
        result = re.sub(r'\n?```$', '', result)

    try:
        segments = json.loads(result)
    except json.JSONDecodeError:
        cleaned = re.sub(r',\s*([}\]])', r'\1', result)
        try:
            segments = json.loads(cleaned)
        except json.JSONDecodeError:
            print(f"  PARSE FAILED")
            return None

    output = {
        "chapter": ch_num,
        "title": title,
        "word_count": wc,
        "segments": segments,
    }

    out_path = BASE_DIR / "edit_logs" / f"ch{ch_num:02d}_script.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2, ensure_ascii=False, encoding="utf-8"))
    print(f"  {len(segments)} segments -> {out_path.name}")
    return output


def main():
    if len(sys.argv) == 2:
        chapters = [int(sys.argv[1])]
    elif len(sys.argv) == 3:
        chapters = list(range(int(sys.argv[1]), int(sys.argv[2]) + 1))
    else:
        chapters = sorted(int(p.stem.split('_')[1]) for p in CHAPTERS_DIR.glob("ch_*.md"))

    for ch in chapters:
        parse_chapter(ch)


if __name__ == "__main__":
    main()
