"""Generate 2 concepts - test."""
import requests, os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path("e:/study/easynoval") / ".env")
api_key = os.environ.get("DEEPSEEK_API_KEY", "")

prompt = """Generate 4 fantasy novel seed concepts. For each: TITLE, HOOK, WORLD, MAGIC/COST, TENSION, THEME. Make them specific and surprising. No chosen ones, no dark lords, no medieval Europe."""

print("Sending request...", flush=True)
r = requests.post(
    "https://api.deepseek.com/v1/chat/completions",
    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    json={
        "model": "deepseek-chat",
        "max_tokens": 5000,
        "temperature": 1.0,
        "messages": [
            {"role": "system", "content": "You are a fantasy novelist."},
            {"role": "user", "content": prompt},
        ],
    },
    timeout=300,
)
print(f"Status: {r.status_code}", flush=True)
result = r.json()["choices"][0]["message"]["content"]
print(result)
