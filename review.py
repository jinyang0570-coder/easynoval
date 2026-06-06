#!/usr/bin/env python3
"""
Deep manuscript review via LLM.
Sends the full novel for dual-persona review:
  1. Literary critic
  2. Professor of fiction

Usage:
  python review.py                    # Review, save to edit_logs/
  python review.py --output reviews.md  # Also save human-readable copy
  python review.py --parse            # Parse last review into actionable items
"""
import json
import re
import sys
import argparse
from pathlib import Path
from datetime import datetime

from api import call_review, REVIEW_MODEL, BASE_DIR, API_BASE

CHAPTERS_DIR = BASE_DIR / "chapters"
LOGS_DIR = BASE_DIR / "edit_logs"

REVIEW_PROMPT = """Read the below novel, "{title}". Review it first as a literary critic
(like a newspaper book review) and then as a professor of fiction. In the later review,
give specific, actionable suggestions for any defects you find. Be fair but honest.
You don't *have* to find defects.

{manuscript}"""


def get_title():
    outline = BASE_DIR / "outline.md"
    if outline.exists():
        first_line = outline.read_text(encoding="utf-8").split("\n")[0]
        title = first_line.lstrip("# ").strip()
        if title:
            return title
    ch1 = CHAPTERS_DIR / "ch_01.md"
    if ch1.exists():
        return ch1.read_text(encoding="utf-8").split("\n")[0].lstrip("# ").strip()
    return "Untitled Novel"


def build_manuscript():
    chapters = sorted(CHAPTERS_DIR.glob("ch_*.md"))
    if not chapters:
        print("ERROR: No chapters found.", file=sys.stderr)
        sys.exit(1)
    parts = [ch.read_text(encoding="utf-8") for ch in chapters]
    manuscript = "\n\n---\n\n".join(parts)
    wc = len(manuscript.split())
    print(f"Manuscript: {len(chapters)} chapters, {wc:,} words", file=sys.stderr)
    return manuscript


def parse_review(review_text):
    """Parse review into structured actionable items."""
    sections = re.split(
        r'(?:Professor|PROFESSOR|professor).*?(?:Review|Assessment|Analysis|Craft)',
        review_text, maxsplit=1
    )
    critic_text = sections[0] if sections else review_text
    professor_text = sections[1] if len(sections) > 1 else ""

    star_match = re.search(r'★+½?|(\d+\.?\d*)\s*/?\s*(?:out of\s*)?(?:five|5)', critic_text)
    stars = None
    if star_match:
        star_str = star_match.group(0)
        stars = star_str.count('★') + (0.5 if '½' in star_str else 0)

    prof_items_raw = re.split(r'\n(?=\d+\.\s+[A-Z])', professor_text)
    items = []
    for section in prof_items_raw:
        if not section.strip():
            continue
        title_match = re.match(r'(\d+)\.\s+(.+?)(?:\n|$)', section)
        if not title_match:
            continue
        num = int(title_match.group(1))
        title = title_match.group(2).strip()

        text_lower = section.lower()
        if any(w in text_lower for w in ['major', 'significant', 'primary']):
            severity = "major"
        elif any(w in text_lower for w in ['minor', 'small', 'slight', 'cosmetic']):
            severity = "minor"
        else:
            severity = "moderate"

        if any(w in text_lower for w in ['cut', 'compress', 'trim']):
            fix_type = "compression"
        elif any(w in text_lower for w in ['add', 'expand', 'introduce']):
            fix_type = "addition"
        elif any(w in text_lower for w in ['repetit', 'recurring', 'frequency']):
            fix_type = "mechanical"
        elif any(w in text_lower for w in ['restructur', 'rearrang', 'move']):
            fix_type = "structural"
        else:
            fix_type = "revision"

        qualified = any(phrase in text_lower for phrase in [
            'individually fine', 'largely successful', 'minor relative to',
            'not a flaw', 'deliberate choice', 'thematically coherent'
        ])

        suggestion = ""
        sugg_match = re.search(
            r'(?:Specific\s+)?[Ss]uggestion[s]?:?\s*\n?(.*?)(?=\n\d+\.|\n\n[A-Z]|\Z)',
            section, re.DOTALL
        )
        if sugg_match:
            suggestion = sugg_match.group(1).strip()[:500]

        items.append({
            "number": num,
            "title": title,
            "severity": severity,
            "type": fix_type,
            "qualified": qualified,
            "suggestion": suggestion,
            "full_text": section.strip()[:1000],
        })

    return {
        "stars": stars,
        "critic_summary": critic_text.strip()[:500],
        "professor_items": items,
        "total_items": len(items),
        "major_items": sum(1 for i in items if i["severity"] == "major"),
        "qualified_items": sum(1 for i in items if i["qualified"]),
        "raw_text": review_text,
    }


def should_stop(parsed_review):
    stars = parsed_review.get("stars", 0) or 0
    total = parsed_review["total_items"]
    major = parsed_review["major_items"]
    qualified = parsed_review["qualified_items"]

    if stars >= 4.5 and major == 0:
        return True, "★★★★½ with no major items"
    if stars >= 4 and total > 0 and qualified / total > 0.5:
        return True, f"★{'★' * int(stars)} with {qualified}/{total} items qualified"
    if total <= 2:
        return True, f"Only {total} items found"
    return False, f"{major} major items, {total - qualified} unqualified"


def cmd_review(args):
    title = get_title()
    manuscript = build_manuscript()
    prompt = REVIEW_PROMPT.format(title=title, manuscript=manuscript)

    print(f"Sending to {REVIEW_MODEL} ({len(prompt):,} chars)...", file=sys.stderr)
    review_text = call_review(prompt, max_tokens=8000, temperature=0.3)

    LOGS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOGS_DIR / f"{timestamp}_review.json"

    parsed = parse_review(review_text)
    parsed["timestamp"] = timestamp
    parsed["title"] = title
    parsed["word_count"] = len(manuscript.split())

    log_path.write_text(json.dumps(parsed, indent=2, default=str, encoding="utf-8"))
    print(f"\nReview saved to {log_path}", file=sys.stderr)

    if args.output:
        Path(args.output).write_text(review_text, encoding="utf-8")
        print(f"Human-readable copy: {args.output}", file=sys.stderr)

    stop, reason = should_stop(parsed)
    print(f"\n{'='*50}")
    print(f"REVIEW SUMMARY")
    print(f"  Stars: {parsed['stars']}")
    print(f"  Items: {parsed['total_items']} ({parsed['major_items']} major)")
    print(f"  Qualified: {parsed['qualified_items']}/{parsed['total_items']}")
    print(f"  Stop revising? {'YES — ' + reason if stop else 'NO — ' + reason}")
    print(f"{'='*50}")

    return parsed


def cmd_parse(args):
    LOGS_DIR.mkdir(exist_ok=True)
    reviews = sorted(LOGS_DIR.glob("*_review.json"), reverse=True)
    if not reviews:
        print("No reviews found. Run: python review.py first")
        sys.exit(1)

    latest = json.loads(reviews[0].read_text(encoding="utf-8"))
    print(f"Latest review: {latest.get('timestamp', 'unknown')}")
    print(f"Stars: {latest.get('stars', '?')}")
    print(f"\nACTIONABLE ITEMS ({latest['total_items']}):")

    for item in latest.get("professor_items", []):
        qual = " [QUALIFIED]" if item["qualified"] else ""
        print(f"\n  {item['number']}. [{item['severity'].upper()}] [{item['type']}]{qual}")
        print(f"     {item['title']}")
        if item["suggestion"]:
            print(f"     Suggestion: {item['suggestion'][:120]}...")

    stop, reason = should_stop(latest)
    print(f"\n{'='*50}")
    print(f"Stop revising? {'YES — ' + reason if stop else 'NO — ' + reason}")
    print(f"{'='*50}")


def main():
    parser = argparse.ArgumentParser(description="Deep manuscript review via LLM")
    parser.add_argument("--output", "-o", default=None, help="Save human-readable review to file")
    parser.add_argument("--parse", action="store_true", help="Parse most recent review")
    args = parser.parse_args()

    from api import check_api_key
    check_api_key()

    if args.parse:
        cmd_parse(args)
    else:
        cmd_review(args)


if __name__ == "__main__":
    main()
