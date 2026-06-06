"""Debug seed generator - with error handling."""
import sys
import traceback
from api import call_writer, check_api_key

try:
    check_api_key()
    print("API key OK", flush=True)
    
    prompt = """Generate 6 fantasy novel seed concepts. Each should be a complete premise you could build a novel from.

For EACH concept, provide:

NUMBER. TITLE (a working title, evocative, not generic)
HOOK: One sentence that would make someone pick up the book. Specific and surprising.
WORLD: What makes this world different? Be concrete and sensory.
MAGIC/COST: What is the core speculative element and what does it COST?
TENSION: The central conflict - both PERSONAL and COSMIC.
THEME: What question does this story explore?
WHY IT'S NOT GENERIC.

Aim for DIVERSITY. No chosen ones, no dark lords, no medieval Europe+elves."""

    print("Calling API...", flush=True)
    result = call_writer(prompt, max_tokens=6000, temperature=1.0,
                         system="You are a fantasy novelist. Generate novel concepts that are SPECIFIC, SURPRISING, and STRUCTURALLY SOUND.")
    print("API response received!", flush=True)
    print(result)
    
except Exception as e:
    print(f"ERROR: {e}", file=sys.stderr, flush=True)
    traceback.print_exc(file=sys.stderr)
