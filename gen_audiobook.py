#!/usr/bin/env python3
"""
Multi-voice audiobook generation via ElevenLabs.
Requires ELEVENLABS_API_KEY in .env.

Usage:
  python gen_audiobook.py 1       # generate chapter 1
  python gen_audiobook.py 1 5     # generate chapters 1-5
  python gen_audiobook.py all     # generate all chapters
"""
import json
import os
import time
import sys
from pathlib import Path

from api import BASE_DIR

ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
MAX_CHARS_PER_CALL = 4500
PAUSE_BETWEEN_CALLS = 3.0

CHAPTERS_DIR = BASE_DIR / "chapters"
SCRIPTS_DIR = BASE_DIR / "edit_logs"
OUTPUT_DIR = BASE_DIR / "audiobook"


def get_client():
    if not ELEVENLABS_API_KEY:
        print("ERROR: ELEVENLABS_API_KEY not set in .env")
        sys.exit(1)
    try:
        from elevenlabs import ElevenLabs
        return ElevenLabs(api_key=ELEVENLABS_API_KEY)
    except ImportError:
        print("ERROR: elevenlabs not installed. Run: pip install elevenlabs")
        sys.exit(1)


def load_script(ch_num):
    script_path = SCRIPTS_DIR / f"ch{ch_num:02d}_script.json"
    if not script_path.exists():
        print(f"  Script not found: {script_path}")
        print(f"  Run gen_audiobook_script.py first.")
        return None
    return json.loads(script_path.read_text(encoding="utf-8"))


def generate_chapter(ch_num, client, voices, test_mode=False):
    script = load_script(ch_num)
    if not script:
        return None

    title = script.get("title", f"Chapter {ch_num}")
    segments = script["segments"]

    if test_mode:
        segments = segments[:10]

    print(f"  Ch {ch_num}: '{title}' → {len(segments)} segments")
    print(f"  (ElevenLabs generation requires API credits)")
    print(f"  Use: gen_audiobook.py --test for a quick test")


def main():
    if len(sys.argv) < 2:
        print("Usage: python gen_audiobook.py [chapter|range|all] [--test]")
        sys.exit(1)

    test_mode = "--test" in sys.argv

    chapters = []
    arg = sys.argv[1]
    if arg == "all":
        chapters = sorted(int(p.stem.split('_')[1]) for p in CHAPTERS_DIR.glob("ch_*.md"))
    elif '-' in arg:
        start, end = arg.split('-')
        chapters = list(range(int(start), int(end) + 1))
    else:
        chapters = [int(arg)]

    client = get_client()
    voices = {}  # Would load from audiobook_voices.json

    for ch in chapters:
        generate_chapter(ch, client, voices, test_mode)
        time.sleep(1)


if __name__ == "__main__":
    main()
