#!/usr/bin/env python3
"""
Draft a single chapter using the writer model.
Usage: python draft_chapter.py 1
"""
import re
import sys
from pathlib import Path

from api import call_writer, BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"


def load_file(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def extract_chapter_outline(outline_text, chapter_num):
    """Extract a specific chapter's outline entry."""
    pattern = rf'### Ch {chapter_num}:.*?(?=### Ch {chapter_num + 1}:|## Foreshadowing|## Act|$)'
    match = re.search(pattern, outline_text, re.DOTALL)
    return match.group(0).strip() if match else "(not found)"


def extract_next_chapter_outline(outline_text, chapter_num):
    """Extract the next chapter's outline (just first few lines for continuity)."""
    next_entry = extract_chapter_outline(outline_text, chapter_num + 1)
    if next_entry == "(not found)":
        return "(final chapter)"
    lines = next_entry.split('\n')[:10]
    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: python draft_chapter.py <chapter_number>")
        sys.exit(1)

    chapter_num = int(sys.argv[1])

    # Load all context
    voice = load_file(BASE_DIR / "voice.md")
    world = load_file(BASE_DIR / "world.md")
    characters = load_file(BASE_DIR / "characters.md")
    outline = load_file(BASE_DIR / "outline.md")

    # Chapter-specific context
    chapter_outline = extract_chapter_outline(outline, chapter_num)
    next_chapter = extract_next_chapter_outline(outline, chapter_num)

    # Previous chapter (if exists)
    prev_path = CHAPTERS_DIR / f"ch_{chapter_num - 1:02d}.md"
    if prev_path.exists():
        prev_text = prev_path.read_text(encoding="utf-8")
        prev_tail = prev_text[-2000:] if len(prev_text) > 2000 else prev_text
    else:
        prev_tail = "(first chapter -- no previous)"

    prompt = f"""Write Chapter {chapter_num}.

VOICE DEFINITION (follow this exactly):
{voice}

THIS CHAPTER'S OUTLINE (hit every beat):
{chapter_outline}

NEXT CHAPTER'S OUTLINE (for continuity):
{next_chapter}

PREVIOUS CHAPTER'S ENDING (continue from here):
{prev_tail}

WORLD BIBLE (reference for worldbuilding details):
{world}

CHARACTER REGISTRY (reference for speech patterns and behavior):
{characters}

WRITING INSTRUCTIONS:
1. Write the COMPLETE chapter. Target ~3,200 words. Do not truncate.
2. Third-person limited, past tense, locked to POV character.
3. Hit ALL numbered beats from the outline in order.
4. Plant ALL foreshadowing elements listed under "Plants."
5. Show sensory detail: what the POV character hears, smells, feels.
6. Dialogue follows speech patterns defined in characters.md.
7. No banned words from voice.md Part 1 guardrails.
8. Vary sentence length. Short sentences for impact. Longer ones to build.
9. Metaphors from the character's experience.
10. Trust the reader. Don't explain what scenes mean.
11. Start in scene, not with exposition. End on a moment, not a summary.
12. NO triadic sensory lists. Never "X. Y. Z."
13. NO "He did not [verb]" more than once per chapter.
14. NO "He thought about [X]" constructions.
15. NO "the way [X] did [Y]" more than twice per chapter.
16. NO over-explaining after showing.
17. MAX 2 section breaks.
18. VARY paragraph length deliberately.
19. At least 70% in-scene (dialogue and action).
20. Dialogue should sound like speech, not prose.

Write the chapter now. Full text, beginning to end.
"""

    print(f"Drafting Chapter {chapter_num}...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.8,
                         system="You are a literary fiction writer drafting a fantasy novel chapter. "
                                 "You write in third-person limited past tense. "
                                 "You follow the voice definition exactly. You hit every beat in the outline. "
                                 "You never use banned words. You show, never tell emotions. "
                                 "Your prose is specific, sensory, grounded. "
                                 "You write the FULL chapter -- do not truncate.")

    # Save
    out_path = CHAPTERS_DIR / f"ch_{chapter_num:02d}.md"
    CHAPTERS_DIR.mkdir(exist_ok=True)
    out_path.write_text(result, encoding="utf-8")
    print(f"Saved to {out_path}", file=sys.stderr)
    print(f"Word count: {len(result.split())}", file=sys.stderr)
    print(result)


if __name__ == "__main__":
    main()
