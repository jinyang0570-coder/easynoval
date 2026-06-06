#!/usr/bin/env python3
"""Generate remaining chapters + foreshadowing ledger."""

import sys
from pathlib import Path

from api import call_writer, BASE_DIR


def main():
    mystery_path = BASE_DIR / "MYSTERY.md"
    if not mystery_path.exists():
        print("ERROR: MYSTERY.md not found")
        sys.exit(1)

    mystery = mystery_path.read_text(encoding="utf-8")

    # Read from temp file (written by gen_outline.py)
    part1_path = Path("/tmp/outline_output.md")
    if not part1_path.exists():
        part1_path = BASE_DIR / ".outline_part1.md"
    if not part1_path.exists():
        print("ERROR: outline part 1 not found (run gen_outline.py first)")
        sys.exit(1)

    part1 = part1_path.read_text(encoding="utf-8")

    prompt = f"""Here are the first 17 chapters of a 24-chapter outline.
The outline was cut off mid-chapter-17. Continue from where it left off, then complete chapters 18-24,
then write the Foreshadowing Ledger.

THE OUTLINE SO FAR:
{part1}

THE CENTRAL MYSTERY (for reference):
{mystery}

Then write:

## Foreshadowing Ledger

| # | Thread | Planted (Ch) | Reinforced (Ch) | Payoff (Ch) | Type |
Include at LEAST 15 threads. Types: object, dialogue, action, symbolic, structural.
Plant-to-payoff distance must be at least 3 chapters.
"""

    print("Calling writer model...", file=sys.stderr)
    result = call_writer(prompt, max_tokens=4000, temperature=0.5,
                         system="You are a novel architect continuing an outline. "
                                 "Every chapter needs: POV, Location, Save the Cat beat, "
                                 "% mark, Emotional arc, Try-fail cycle, Beats, Plants, Payoffs, "
                                 "Character movement, The lie, Word count target.")
    print(result)


if __name__ == "__main__":
    main()
