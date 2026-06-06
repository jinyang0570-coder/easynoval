#!/usr/bin/env python3
"""Apply adversarial edit cuts to chapter files.
No LLM calls — pure text manipulation.

Usage:
  python apply_cuts.py 12                              # apply cuts to ch 12
  python apply_cuts.py all                             # apply cuts to all chapters
  python apply_cuts.py all --types OVER-EXPLAIN REDUNDANT  # filter by type
  python apply_cuts.py all --min-fat 17                # only chapters with >=17% fat
  python apply_cuts.py all --dry-run                   # show what would be cut
"""

import argparse
import json
import re
import sys
from pathlib import Path

from api import BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"
EDIT_LOGS_DIR = BASE_DIR / "edit_logs"

VALID_TYPES = {"OVER-EXPLAIN", "REDUNDANT", "FAT", "TELL", "STRUCTURAL", "GENERIC"}
MIN_QUOTE_LEN = 25


def load_cuts(chapter_num: int) -> dict | None:
    cuts_file = EDIT_LOGS_DIR / f"ch{chapter_num:02d}_cuts.json"
    if not cuts_file.exists():
        return None
    try:
        return json.loads(cuts_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(f"  WARNING: failed to parse {cuts_file.name}: {exc}")
        return None


def chapter_path(chapter_num: int) -> Path:
    return CHAPTERS_DIR / f"ch_{chapter_num:02d}.md"


def find_and_remove(text: str, quote: str) -> tuple[str, bool, str]:
    """Find and remove quote from text. Returns (new_text, success, reason)."""
    count = text.count(quote)
    if count == 1:
        text = text.replace(quote, "", 1)
        return text, True, ""

    if count > 1:
        return text, False, f"ambiguous ({count} matches)"

    # Normalized whitespace match
    ws = re.compile(r"\s+")
    norm_quote = ws.sub(" ", quote).strip()
    if len(norm_quote) < MIN_QUOTE_LEN:
        return text, False, "quote too short after normalization"

    tokens = norm_quote.split(" ")
    pattern = r"\s+".join(re.escape(t) for t in tokens)
    matches = list(re.finditer(pattern, text))
    if len(matches) == 1:
        m = matches[0]
        text = text[:m.start()] + text[m.end():]
        return text, True, ""
    if len(matches) > 1:
        return text, False, f"ambiguous after ws-norm ({len(matches)} matches)"

    return text, False, "not found"


def collapse_blank_lines(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text)


def discover_chapters() -> list[int]:
    nums = set()
    for p in EDIT_LOGS_DIR.glob("ch*_cuts.json"):
        m = re.match(r"ch(\d+)_cuts\.json", p.name)
        if m:
            nums.add(int(m.group(1)))
    return sorted(nums)


def process_chapter(chapter_num: int, type_filter: set[str] | None,
                    min_fat: int, dry_run: bool) -> dict:
    stats = {"applied": 0, "failed": 0, "skipped": 0, "words_removed": 0, "error": None}

    data = load_cuts(chapter_num)
    if data is None:
        stats["error"] = "no cuts file"
        return stats

    fat_pct = data.get("overall_fat_percentage", 0)
    if fat_pct < min_fat:
        stats["skipped"] = len(data.get("cuts", []))
        stats["error"] = f"fat {fat_pct}% < threshold {min_fat}%"
        return stats

    cuts = data.get("cuts", [])
    if not cuts:
        stats["error"] = "no cuts in file"
        return stats

    ch_path = chapter_path(chapter_num)
    if not ch_path.exists():
        stats["error"] = f"{ch_path.name} not found"
        return stats

    text = ch_path.read_text(encoding="utf-8")
    original_words = len(text.split())

    for cut in cuts:
        quote = cut.get("quote", "")
        cut_type = cut.get("type", "UNKNOWN")
        reason = cut.get("reason", "")

        if type_filter and cut_type not in type_filter:
            stats["skipped"] += 1
            continue

        if len(quote.strip()) < MIN_QUOTE_LEN:
            stats["skipped"] += 1
            if not dry_run:
                print(f"  SKIP [{cut_type}] quote too short")
            continue

        if dry_run:
            preview = quote[:80].replace("\n", "\\n")
            if len(quote) > 80:
                preview += "..."
            words = len(quote.split())
            print(f"  CUT  [{cut_type}] ~{words}w: {preview}")
            stats["applied"] += 1
            stats["words_removed"] += words
            continue

        new_text, success, fail_reason = find_and_remove(text, quote)
        if success:
            words_cut = len(quote.split())
            stats["applied"] += 1
            stats["words_removed"] += words_cut
            text = new_text
            preview = quote[:60].replace("\n", "\\n")
            if len(quote) > 60:
                preview += "..."
            print(f"  CUT  [{cut_type}] ~{words_cut}w: {preview}")
        else:
            stats["failed"] += 1
            preview = quote[:60].replace("\n", "\\n")
            if len(quote) > 60:
                preview += "..."
            print(f"  FAIL [{cut_type}] {fail_reason}: {preview}")

    if not dry_run and stats["applied"] > 0:
        text = collapse_blank_lines(text)
        ch_path.write_text(text, encoding="utf-8")
        new_words = len(text.split())
        print(f"  SAVED {ch_path.name}: {original_words} -> {new_words} words")

    return stats


def main():
    parser = argparse.ArgumentParser(description="Apply adversarial edit cuts")
    parser.add_argument("chapter", help="Chapter number or 'all'")
    parser.add_argument("--types", nargs="+", metavar="TYPE",
                        choices=sorted(VALID_TYPES),
                        help="Only apply cuts of these types")
    parser.add_argument("--min-fat", type=int, default=0, metavar="PCT",
                        help="Only process chapters with fat% >= this")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be cut without modifying")
    args = parser.parse_args()

    type_filter = set(args.types) if args.types else None

    if args.chapter.lower() == "all":
        chapters = discover_chapters()
        if not chapters:
            print("No cuts files found in edit_logs/")
            sys.exit(1)
    else:
        try:
            chapters = [int(args.chapter)]
        except ValueError:
            parser.error(f"Invalid chapter: {args.chapter!r}")

    mode = "DRY RUN" if args.dry_run else "APPLY"
    type_info = f", types={','.join(sorted(type_filter))}" if type_filter else ""
    fat_info = f", min-fat={args.min_fat}%" if args.min_fat > 0 else ""
    print(f"=== apply_cuts [{mode}] chapters={len(chapters)}{type_info}{fat_info} ===\n")

    totals = {"applied": 0, "failed": 0, "skipped": 0, "words_removed": 0}

    for ch_num in chapters:
        label = f"ch{ch_num:02d}"
        print(f"--- {label} ---")
        stats = process_chapter(ch_num, type_filter, args.min_fat, args.dry_run)
        if stats["error"]:
            print(f"  {stats['error']}")
        for k in totals:
            totals[k] += stats[k]
        print()

    print("=" * 50)
    print(f"Applied: {totals['applied']}  |  Failed: {totals['failed']}  |  Skipped: {totals['skipped']}")
    print(f"Words removed: ~{totals['words_removed']}")
    if args.dry_run:
        print("(dry run -- no files modified)")
    print("=" * 50)

    if totals["failed"] > 0:
        sys.exit(2)


if __name__ == "__main__":
    main()
