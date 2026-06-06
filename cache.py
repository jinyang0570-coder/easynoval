"""
cache.py — API response cache for easynoval.

Caches LLM responses by prompt hash. Saves tokens on re-runs.
Zero quality impact — identical prompts get identical cached responses.
"""
import hashlib
import json
import time
from pathlib import Path

CACHE_DIR = Path(__file__).parent / ".api_cache"
CACHE_DIR.mkdir(exist_ok=True)

# Stats
_hits = 0
_misses = 0


def _hash(prompt: str, system: str, model: str, temperature: float) -> str:
    """Generate a unique hash for a prompt combination."""
    raw = f"{model}|{temperature}|{system}|{prompt}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def get(prompt: str, system: str = "", model: str = "deepseek-chat",
        temperature: float = 0.7) -> str | None:
    """Get cached response. Returns None if not cached."""
    key = _hash(prompt, system, model, temperature)
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        global _hits
        _hits += 1
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        return data["response"]
    global _misses
    _misses += 1
    return None


def set(prompt: str, response: str, system: str = "", model: str = "deepseek-chat",
       temperature: float = 0.7):
    """Cache a response."""
    key = _hash(prompt, system, model, temperature)
    cache_file = CACHE_DIR / f"{key}.json"
    cache_file.write_text(json.dumps({
        "response": response,
        "model": model,
        "temperature": temperature,
        "timestamp": time.time(),
    }, ensure_ascii=False), encoding="utf-8")


def stats() -> dict:
    return {"hits": _hits, "misses": _misses, "cache_dir": str(CACHE_DIR)}


def clear():
    """Clear all cached responses."""
    for f in CACHE_DIR.glob("*.json"):
        f.unlink()
    print(f"Cache cleared ({len(list(CACHE_DIR.glob('*.json')))} files removed)")
