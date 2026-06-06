#!/usr/bin/env python3
"""
One-shot characters.md generator for foundation phase.
Reads seed.txt + voice.md + world.md + CRAFT.md, calls writer model.
"""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    seed_path = BASE_DIR / "seed.txt"
    world_path = BASE_DIR / "world.md"
    voice_path = BASE_DIR / "voice.md"
    craft_path = BASE_DIR / "CRAFT.md"

    if not seed_path.exists():
        print("ERROR: seed.txt not found. Run seed.py first.")
        sys.exit(1)

    seed = seed_path.read_text(encoding="utf-8")
    world = world_path.read_text(encoding="utf-8") if world_path.exists() else ""
    voice = voice_path.read_text(encoding="utf-8") if voice_path.exists() else ""
    craft = craft_path.read_text(encoding="utf-8") if craft_path.exists() else ""

    # Voice Part 2 only
    voice_part2 = voice
    if voice:
        voice_lines = voice.split('\n')
        for i, line in enumerate(voice_lines):
            if 'Part 2' in line:
                voice_part2 = '\n'.join(voice_lines[i:])
                break

    prompt = f"""Build a complete character registry for this fantasy novel. This is CHARACTERS.MD --
the definitive reference for WHO exists in this story, what drives them, how they speak,
and what secrets they carry.

SEED CONCEPT:
{seed}

WORLD BIBLE (the world these characters inhabit):
{world}

VOICE IDENTITY (the novel's tone):
{voice_part2}

CHARACTER CRAFT REQUIREMENTS (from CRAFT.md):

### The Three Sliders (Sanderson)
Every character has three independent dials (0-10):
  PROACTIVITY  LIKABILITY  COMPETENCE
Rule: compelling = HIGH on at least TWO, or HIGH on one with clear growth.

### Wound / Want / Need / Lie Framework
  GHOST -> WOUND -> LIE -> WANT (external goal driven by Lie)
                          -> NEED (internal truth, opposes Lie)

### Dialogue Distinctiveness (8 dimensions)
1. Vocabulary level  2. Sentence length  3. Contractions/formality
4. Verbal tics  5. Question vs statement ratio  6. Interruption patterns
7. Metaphor domain  8. Directness vs indirectness

FOR EACH CHARACTER INCLUDE:
- Name, age, role
- Ghost/Wound/Want/Need/Lie chain (for major characters)
- Three sliders with numbers and justification
- Arc type and arc trajectory
- Speech pattern (all 8 dimensions, with example lines)
- Physical appearance (specific, not generic)
- Physical habits and unconscious tells
- Secrets
- Key relationships
- Thematic role

IMPORTANT:
- Characters must INTERCONNECT. Their wants should conflict.
- Every secret should be something that would CHANGE the story if revealed.
- Speech patterns must be distinct enough to pass the no-tags test.
- Target ~3000-4000 words. Dense character work, not padding.
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.7,
                         system="You are a character designer with deep knowledge of "
                                 "wound/want/need/lie frameworks and dialogue distinctiveness. "
                                 "You create characters who feel like real people with "
                                 "contradictions, secrets, and speech patterns you can hear. "
                                 "You never use AI slop words. You write in clean, direct prose.")
    print(result)


if __name__ == "__main__":
    main()
