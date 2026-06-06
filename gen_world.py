#!/usr/bin/env python3
"""
One-shot world.md generator for foundation phase.
Reads seed.txt + voice.md, calls the writer model, outputs world.md content.
"""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    seed_path = BASE_DIR / "seed.txt"
    voice_path = BASE_DIR / "voice.md"
    craft_path = BASE_DIR / "CRAFT.md"

    if not seed_path.exists():
        print("ERROR: seed.txt not found. Run seed.py first.")
        sys.exit(1)

    seed = seed_path.read_text(encoding="utf-8")
    voice = voice_path.read_text(encoding="utf-8") if voice_path.exists() else ""
    craft = craft_path.read_text(encoding="utf-8") if craft_path.exists() else ""

    # Extract voice Part 2 only (the novel-specific voice)
    voice_part2 = voice
    if voice:
        voice_lines = voice.split('\n')
        for i, line in enumerate(voice_lines):
            if 'Part 2' in line:
                voice_part2 = '\n'.join(voice_lines[i:])
                break

    prompt = f"""Build a complete world bible for this fantasy novel. This is the WORLD.MD file --
the definitive reference for everything that EXISTS in this world. A writer should be able
to resolve any worldbuilding question from this document alone.

SEED CONCEPT:
{seed}

VOICE IDENTITY (the tone and register of this novel):
{voice_part2}

CRAFT REQUIREMENTS (from CRAFT.md -- follow these):
- Magic system needs HARD RULES with COSTS and LIMITATIONS
- Limitations >= powers in narrative prominence
- Trace implications of magic through society, economy, law, religion
- At least 2-3 societal implications of magic explored in depth
- History must create PRESENT-DAY TENSIONS that drive the plot (not just backdrop)
- Geography must be specific and sensory (not generic fantasy)
- Iceberg principle: imply more than you state
- Interconnection: pulling one thread should move everything

STRUCTURE THE DOCUMENT WITH THESE SECTIONS:

## Cosmology & History
## Magic System
### Hard Rules (NEVER violate)
### Soft Rules (can bend for story)
## Geography
## Factions & Politics
## Cultural Details
## Internal Consistency Rules

IMPORTANT:
- Be SPECIFIC. Not "the city has districts" but name them, describe them, give them sensory signatures.
- Every rule should have a COST or LIMITATION stated alongside it.
- Include 2-3 facts per section that are unexplained, hinting at deeper systems (iceberg depth).
- Facts should INTERCONNECT: the magic should shape the politics, the geography should shape the culture.
- Write in clean, direct prose. No AI slop. No "rich tapestry." No "delving."
- The world should feel grounded and LIVED-IN.
- Target ~3000-4000 words. Dense, not padded.
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.7,
                         system="You are a fantasy worldbuilder. "
                                 "You write world bibles that are specific, interconnected, and imply depth "
                                 "beyond what's stated. You never use AI slop words (delve, tapestry, myriad, etc). "
                                 "You write in clean, direct prose. Every rule has a cost. Every cultural detail "
                                 "implies a history. Every location has a sensory signature.")
    print(result)


if __name__ == "__main__":
    main()
