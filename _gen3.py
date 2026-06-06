"""Generate concepts using urllib (no external HTTP lib)."""
import os
import json
import urllib.request
import urllib.error
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
api_key = os.environ.get("DEEPSEEK_API_KEY", "")

prompt = """Generate 6 fantasy novel seed concepts. Each should be a complete premise.

For EACH concept, provide:
NUMBER. TITLE
HOOK: One sentence that would make someone pick up the book.
WORLD: What makes this world different? Be concrete and sensory.
MAGIC/COST: The core magic and its cost. Limitations > powers.
TENSION: Central conflict - both PERSONAL and COSMIC.
THEME: What question does this story explore?
WHY IT'S NOT GENERIC.

Aim for diversity. No chosen ones, no dark lords, no medieval Europe."""

payload = json.dumps({
    "model": "deepseek-chat",
    "max_tokens": 8000,
    "temperature": 1.0,
    "messages": [
        {"role": "system", "content": "You are a fantasy novelist. Generate novel concepts that are SPECIFIC, SURPRISING, and STRUCTURALLY SOUND."},
        {"role": "user", "content": prompt}
    ]
}).encode("utf-8")

req = urllib.request.Request(
    "https://api.deepseek.com/v1/chat/completions",
    data=payload,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    method="POST"
)

print("Sending request via urllib...", flush=True)
try:
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        result = data["choices"][0]["message"]["content"]
        print(result, flush=True)
except Exception as e:
    print(f"ERROR: {e}", flush=True)
