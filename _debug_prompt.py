"""Debug: check prompt size for gen_world.py"""
from pathlib import Path
from api import BASE_DIR

seed_path = BASE_DIR / "seed.txt"
voice_path = BASE_DIR / "voice.md"
craft_path = BASE_DIR / "CRAFT.md"

seed = seed_path.read_text(encoding="utf-8")
voice = voice_path.read_text(encoding="utf-8") if voice_path.exists() else ""
craft = craft_path.read_text(encoding="utf-8") if craft_path.exists() else ""

# Extract voice Part 2
voice_part2 = voice
if voice:
    voice_lines = voice.split('\n')
    for i, line in enumerate(voice_lines):
        if 'Part 2' in line:
            voice_part2 = '\n'.join(voice_lines[i:])
            break

# Approximate prompt size (same structure as gen_world.py)
prompt = f"""Build a complete world bible for this fantasy novel...

SEED CONCEPT:
{seed}

VOICE IDENTITY:
{voice_part2}

CRAFT REQUIREMENTS:
{craft[:500]}
"""

print(f"seed.txt: {len(seed)} chars / {len(seed.split())} words")
print(f"voice.md: {len(voice)} chars")
print(f"Prompt total: ~{len(prompt)} chars / ~{len(prompt.split())} words")
print(f"Prompt total tokens (est): ~{len(prompt)//4}")
