"""Quick seed generator."""
from api import call_writer

prompt = """Generate 6 fantasy novel seed concepts. Each should be a complete premise you could build a novel from.

For EACH concept, provide:

NUMBER. TITLE (a working title, evocative, not generic)
HOOK: One sentence that would make someone pick up the book. Specific and surprising.
WORLD: What makes this world different? Be concrete and sensory. What specific, unusual thing defines this place?
MAGIC/COST: What is the core speculative element and what does it COST? Limitations > powers.
TENSION: What's the central conflict? It must be both PERSONAL (one character's specific problem) and COSMIC (affects the world).
THEME: What question does this story explore?
WHY IT'S NOT GENERIC: One sentence on what makes this different.

Aim for DIVERSITY across the 6 concepts:
- At least one non-human-centric world
- At least one more literary/quiet than epic
- At least one set outside typical European-inspired setting
- Mix of tones: dark, warm, weird, melancholy, whimsical

DO NOT generate:
- Chosen one prophecies
- Dark lord / ultimate evil as main antagonist
- Medieval Europe + elves/dwarves/orcs
- Academy or school for magic settings
"""

result = call_writer(prompt, max_tokens=8000, temperature=1.0,
                     system="You are a fantasy novelist with deep knowledge of the genre's best works. You generate novel concepts that are SPECIFIC, SURPRISING, and STRUCTURALLY SOUND.")
print(result)
