"""
easynoval — Unified LLM API adapter.

Provides a single interface for calling any OpenAI-compatible API
(DeepSeek, OpenAI, etc.). All pipeline scripts import from here
instead of defining their own API call logic.

Environment variables:
    DEEPSEEK_API_KEY           — API key (required)
    AUTONOVEL_API_BASE_URL     — API endpoint base (default: https://api.deepseek.com)
    AUTONOVEL_WRITER_MODEL     — Model for drafting/generation (default: deepseek-chat)
    AUTONOVEL_JUDGE_MODEL      — Model for evaluation (default: deepseek-chat)
    AUTONOVEL_REVIEW_MODEL     — Model for deep review (default: deepseek-chat)
"""

import os
from pathlib import Path
from dotenv import load_dotenv

import requests
from typing import Optional

import cache

# ── Load .env ──────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

# ── Credentials ────────────────────────────────────────────────────
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
API_BASE = os.environ.get("AUTONOVEL_API_BASE_URL", "https://api.deepseek.com")

# ── Model names ────────────────────────────────────────────────────
WRITER_MODEL = os.environ.get("AUTONOVEL_WRITER_MODEL", "deepseek-chat")
JUDGE_MODEL = os.environ.get("AUTONOVEL_JUDGE_MODEL", "deepseek-chat")
REVIEW_MODEL = os.environ.get("AUTONOVEL_REVIEW_MODEL", "deepseek-chat")

# ── Anthropic backward-compatible env vars ─────────────────────────
# If ANTHROPIC_API_KEY is set but DEEPSEEK_API_KEY is not, use it
if not DEEPSEEK_API_KEY:
    DEEPSEEK_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# ── Core caller ────────────────────────────────────────────────────

def call_llm(
    model: str,
    system: str = "",
    messages: Optional[list] = None,
    temperature: float = 0.7,
    max_tokens: int = 16000,
    timeout: int = 600,
) -> str:
    """Call any OpenAI-compatible LLM API, with response caching.

    Args:
        model: Model name (e.g. 'deepseek-chat', 'gpt-4o')
        system: System prompt
        messages: List of message dicts [{"role": "user", "content": "..."}]
        temperature: Sampling temperature
        max_tokens: Maximum output tokens
        timeout: Request timeout in seconds

    Returns:
        The model's text response.
    """
    if messages is None:
        messages = []

    # Build the user prompt string (for cache key)
    prompt_text = "\n".join(m.get("content", "") for m in messages if m.get("content"))

    # Check cache first
    cached = cache.get(prompt_text, system, model, temperature)
    if cached is not None:
        return cached

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "content-type": "application/json",
    }

    # Build message list: system prompt first, then user messages
    full_messages: list = []
    if system:
        full_messages.append({"role": "system", "content": system})
    full_messages.extend(messages)

    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": full_messages,
    }

    try:
        resp = requests.post(
            f"{API_BASE}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=(30, 180),
        )
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        raise TimeoutError(f"API request timed out (connect=30s, read={timeout}s)")
    except requests.exceptions.ConnectionError as e:
        raise ConnectionError(f"API connection failed: {e}")
    data = resp.json()

    result = data["choices"][0]["message"]["content"]

    # Cache the response
    cache.set(prompt_text, result, system, model, temperature)

    return result
    return data["choices"][0]["message"]["content"]


# ── Convenience wrappers ───────────────────────────────────────────

def call_writer(
    prompt: str,
    max_tokens: int = 16000,
    temperature: float = 0.7,
    system: str = "",
) -> str:
    """Call the writer model with a user prompt."""
    return call_llm(
        model=WRITER_MODEL,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )


def call_judge(
    prompt: str,
    max_tokens: int = 2000,
    temperature: float = 0.3,
    system: str = "",
) -> str:
    """Call the judge model (evaluation, comparison, editing)."""
    return call_llm(
        model=JUDGE_MODEL,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )


def call_review(
    prompt: str,
    max_tokens: int = 8000,
    temperature: float = 0.3,
    system: str = "",
) -> str:
    """Call the review model (deep manuscript review)."""
    return call_llm(
        model=REVIEW_MODEL,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )


def check_api_key():
    """Exit with error if no API key is configured."""
    if not DEEPSEEK_API_KEY:
        print("ERROR: DEEPSEEK_API_KEY not set in .env", file=__import__("sys").stderr)
        print("  Copy .env.example to .env and add your key.", file=__import__("sys").stderr)
        __import__("sys").exit(1)
