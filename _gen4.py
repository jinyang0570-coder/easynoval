"""Try DeepSeek with correct model name and debug."""
import os, json, urllib.request, sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
api_key = os.environ.get("DEEPSEEK_API_KEY", "")

# Try with a very modest request
prompt = "Generate 2 fantasy novel ideas. Keep each to 3 sentences: concept name, hook, and what makes it unique."

payload = json.dumps({
    "model": "deepseek-chat",
    "max_tokens": 1000,
    "temperature": 0.8,
    "messages": [
        {"role": "system", "content": "You are a creative fantasy writer."},
        {"role": "user", "content": prompt}
    ]
}).encode("utf-8")

print(f"Payload size: {len(payload)} bytes", flush=True)
print("Sending...", flush=True)

req = urllib.request.Request(
    "https://api.deepseek.com/v1/chat/completions",
    data=payload,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        print(f"Status: {resp.status}", flush=True)
        data = json.loads(resp.read().decode("utf-8"))
        print(data["choices"][0]["message"]["content"], flush=True)
except Exception as e:
    print(f"ERROR: {e}", flush=True)
    sys.exit(1)
