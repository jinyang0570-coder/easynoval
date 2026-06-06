#!/usr/bin/env python3
"""
Generate canon.md by extracting all hard facts from world.md + characters.md.
"""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    for f in ["seed.txt", "world.md", "characters.md"]:
        if not (BASE_DIR / f).exists():
            print(f"ERROR: {f} not found")
            sys.exit(1)

    seed = (BASE_DIR / "seed.txt").read_text(encoding="utf-8")
    world = (BASE_DIR / "world.md").read_text(encoding="utf-8")
    characters = (BASE_DIR / "characters.md").read_text(encoding="utf-8")

    prompt = f"""Extract EVERY hard fact from these planning documents into a structured canon database.
A "hard fact" is anything a writer must not contradict: names, ages, dates, physical descriptions,
rules of the magic system, geography, relationships, established events.

SOURCE DOCUMENTS:

=== SEED.TXT ===
{seed}

=== WORLD.MD ===
{world}

=== CHARACTERS.MD ===
{characters}

FORMAT THE OUTPUT AS CANON.MD with these categories:

## Geography
## Timeline
## Magic System Rules
## Character Facts
## Political / Factional
## Cultural
## Established In-Story

RULES:
- One fact per bullet point. Short. Specific. Checkable.
- Include the source (world.md or characters.md) in parentheses after each fact.
- Aim for 80-120 entries minimum. Be exhaustive.
- If two documents give slightly different details, note the discrepancy.
- DO NOT invent facts. Only record what's explicitly stated.
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.2,
                         system="You are a continuity editor extracting hard facts from fantasy novel "
                                 "planning documents. You are precise, exhaustive, and never invent facts "
                                 "that aren't in the source material. Every entry must be traceable to a "
                                 "specific statement in the source documents.")
    print(result)


if __name__ == "__main__":
    main()
