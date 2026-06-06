#!/usr/bin/env python3
"""Generate outline.md from seed + world + characters + mystery + craft."""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    for f in ["seed.txt", "world.md", "characters.md", "MYSTERY.md", "CRAFT.md"]:
        if not (BASE_DIR / f).exists():
            print(f"ERROR: {f} not found")
            sys.exit(1)

    seed = (BASE_DIR / "seed.txt").read_text(encoding="utf-8")
    world = (BASE_DIR / "world.md").read_text(encoding="utf-8")
    characters = (BASE_DIR / "characters.md").read_text(encoding="utf-8")
    mystery = (BASE_DIR / "MYSTERY.md").read_text(encoding="utf-8")
    craft = (BASE_DIR / "CRAFT.md").read_text(encoding="utf-8")

    # Voice Part 2 only
    voice = (BASE_DIR / "voice.md").read_text(encoding="utf-8") if (BASE_DIR / "voice.md").exists() else ""
    voice_part2 = voice
    if voice:
        voice_lines = voice.split('\n')
        for i, line in enumerate(voice_lines):
            if 'Part 2' in line:
                voice_part2 = '\n'.join(voice_lines[i:])
                break

    prompt = f"""Build a complete chapter outline for this fantasy novel. Target: 22-26 chapters,
~80,000 words total (~3,000-4,000 words per chapter).

SEED CONCEPT:
{seed}

THE CENTRAL MYSTERY (author's eyes only -- reader discovers gradually):
{mystery}

WORLD BIBLE:
{world}

CHARACTER REGISTRY:
{characters}

VOICE (tone and register):
{voice_part2}

CRAFT REFERENCE (structures to follow):
{craft}

BUILD THE OUTLINE WITH:

## Act Structure
Map out Act I (0-23%), Act II Part 1 (23-50%), Act II Part 2 (50-77%), Act III (77-100%).

## Chapter-by-Chapter Outline
For EACH chapter, provide:
### Ch N: [Title]
- **POV:** (third-person limited)
- **Location:**
- **Save the Cat beat:**
- **% mark:**
- **Emotional arc:**
- **Try-fail cycle:** Yes-but / No-and / No-but / Yes-and
- **Beats:** 3-5 specific scene beats
- **Plants:** Foreshadowing elements planted
- **Payoffs:** Foreshadowing elements that pay off here
- **Character movement:**
- **The lie:**
- **~Word count target:**

## Foreshadowing Ledger
A table tracking every planted thread:
| Thread | Planted (Ch) | Reinforced (Ch) | Payoff (Ch) | Type |
Include at LEAST 15 threads.
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.5,
                         system="You are a novel architect with deep knowledge of Save the Cat beats, "
                                 "Sanderson's plotting principles, Dan Harmon's Story Circle. "
                                 "You build outlines that an author can draft from without inventing structure "
                                 "on the fly. You never use AI slop words.")
    print(result)
    
    # Save to temp file for gen_outline_part2.py
    tmp_path = Path("/tmp/outline_output.md")
    try:
        tmp_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(result, encoding="utf-8")
    except Exception:
        # Fallback: save to project dir
        (BASE_DIR / ".outline_part1.md").write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
