"""Quick seed generator v2 - using requests."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
api_key = os.environ.get("DEEPSEEK_API_KEY", "")

import requests

prompt = """Generate 6 fantasy novel seed concepts. Each should be a complete premise you could build a novel from.

For EACH concept, provide:

NUMBER. TITLE (a working title, evocative, not generic)
HOOK: One sentence that would make someone pick up the book. Specific and surprising.
WORLD: What makes this world different? Be concrete and sensory.
MAGIC/COST: What is the core speculative element and what does it COST? Limitations > powers.
TENSION: The central conflict. It must be both PERSONAL and COSMIC.
THEME: What question does this story explore?
WHY IT'S NOT GENERIC.

Aim for DIVERSITY. No chosen ones, no dark lords, no medieval Europe+elves."""

system_prompt = "You are a fantasy novelist. Generate novel concepts that are SPECIFIC, SURPRISING, and STRUCTURALLY SOUND."

payload = {
    "model": "deepseek-chat",
    "max_tokens": 8000,
    "temperature": 1.0,
    "messages": [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
    ]
}

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

print("Calling DeepSeek API...", flush=True)
resp = requests.post(
    "https://api.deepseek.com/v1/chat/completions",
    headers=headers,
    json=payload,
    timeout=600
)
resp.raise_for_status()
data = resp.json()
result = data["choices"][0]["message"]["content"]
print(result)
