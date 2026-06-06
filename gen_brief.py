#!/usr/bin/env python3
"""
Auto-generate revision briefs from reader panel feedback, evaluation results,
or adversarial cuts. No LLM calls — pure file processing.

Usage:
  python gen_brief.py --panel 12    # brief from panel feedback for ch 12
  python gen_brief.py --eval 12     # brief from eval callouts for ch 12
  python gen_brief.py --cuts 12     # brief from adversarial cuts for ch 12
  python gen_brief.py --auto        # auto-detect weakest chapter and generate
"""
import argparse
import json
import re
import sys
from pathlib import Path

from api import BASE_DIR

CHAPTERS_DIR = BASE_DIR / "chapters"
EDIT_LOGS_DIR = BASE_DIR / "edit_logs"
EVAL_LOGS_DIR = BASE_DIR / "eval_logs"
BRIEFS_DIR = BASE_DIR / "briefs"
VOICE_PATH = BASE_DIR / "voice.md"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def chapter_path(ch: int) -> Path:
    return CHAPTERS_DIR / f"ch_{ch:02d}.md"


def chapter_text(ch: int) -> str:
    p = chapter_path(ch)
    if not p.exists():
        sys.exit(f"ERROR: chapter file not found: {p}")
    return p.read_text(encoding="utf-8")


def chapter_title(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            title = re.sub(r"^#+\s*", "", line)
            title = re.sub(r"^Chapter\s+(?:\d+|[A-Z][a-z]+(?:-[A-Z][a-z]+)*)\s*[:—–-]*\s*",
                           "", title, flags=re.I)
            return title.strip() if title.strip() else "Untitled"
    return "Untitled"


def word_count(text: str) -> int:
    return len(text.split())


def extract_voice_rules() -> list[str]:
    if not VOICE_PATH.exists():
        return ["(voice.md not found)"]
    voice = VOICE_PATH.read_text(encoding="utf-8")
    rules = [
        "Body-first emotion (jaw, ribs, tongue before naming the feeling)",
        "No telling after showing",
        "No triadic sensory lists",
        "70%+ in-scene (dialogue and action, not summary)",
        "Dialogue: clipped, subtext-heavy, 'said' default, no adverb tags",
        "Sentence rhythm: mixed meter, fragments for pain, long for perception",
        "Vocabulary from craft/trade/body wells — no generic fantasy diction",
        "No paragraph-template-machine (vary structure)",
        "Max 1-2 em dashes per page",
    ]
    return rules


def latest_full_eval() -> Path | None:
    if not EVAL_LOGS_DIR.exists():
        return None
    fulls = sorted(EVAL_LOGS_DIR.glob("*_full.json"))
    return fulls[-1] if fulls else None


def latest_chapter_eval(ch: int) -> Path | None:
    if not EVAL_LOGS_DIR.exists():
        return None
    matches = sorted(EVAL_LOGS_DIR.glob(f"*_ch{ch:02d}.json"))
    matches += sorted(EVAL_LOGS_DIR.glob(f"*_ch{ch}.json"))
    matches = sorted(set(matches))
    return matches[-1] if matches else None


def load_panel() -> dict | None:
    p = EDIT_LOGS_DIR / "reader_panel.json"
    if not p.exists():
        return None
    return load_json(p)


def load_cuts(ch: int) -> dict | None:
    p = EDIT_LOGS_DIR / f"ch{ch:02d}_cuts.json"
    if not p.exists():
        return None
    return load_json(p)


def panel_mentions_for_chapter(panel: dict, ch: int) -> dict:
    readers = panel.get("readers", {})
    disagreements = panel.get("disagreements", [])

    mentions = {k: [] for k in [
        "momentum_loss", "worst_scene", "cut_candidate", "best_scene",
        "thinnest_character", "missing_scene", "earned_ending"
    ]}

    ch_re = re.compile(rf"\b(?:Chapter|Ch\.?)\s*{ch}\b", re.I)
    for reader_name, reader_data in readers.items():
        for key in mentions:
            text = reader_data.get(key, "")
            if ch_re.search(text):
                mentions[key].append(f"[{reader_name}] {text}")

    flagged_issues = []
    for d in disagreements:
        if d.get("chapter") == ch:
            q = d.get("question", "")
            flagged = d.get("flagged_by", [])
            flagged_issues.append(f"{q}: flagged by {len(flagged)}/4 readers ({', '.join(flagged)})")

    return {"mentions": mentions, "flagged_issues": flagged_issues}


def build_panel_brief(ch: int) -> str:
    panel = load_panel()
    if panel is None:
        sys.exit("ERROR: reader_panel.json not found")

    text = chapter_text(ch)
    title = chapter_title(text)
    wc = word_count(text)
    info = panel_mentions_for_chapter(panel, ch)
    mentions = info["mentions"]
    flagged = info["flagged_issues"]
    voice_rules = extract_voice_rules()

    negative_keys = ["momentum_loss", "worst_scene", "cut_candidate"]
    neg_count = sum(len(mentions[k]) for k in negative_keys)
    if len(mentions["cut_candidate"]) > 0:
        brief_type = "COMPRESS"
    elif len(mentions["worst_scene"]) > 0:
        brief_type = "DRAMATIZE"
    elif len(mentions["momentum_loss"]) > 0:
        brief_type = "TIGHTEN"
    else:
        brief_type = "REVISE"

    problem_parts = []
    if flagged:
        problem_parts.append("Panel disagreement flags:\n" + "\n".join(f"- {f}" for f in flagged))
    for key in negative_keys:
        if mentions[key]:
            problem_parts.append(f"### {key.replace('_', ' ').title()}")
            for m in mentions[key]:
                snippet = m[:500] + "..." if len(m) > 500 else m
                problem_parts.append(snippet)

    keep_parts = []
    if mentions["best_scene"]:
        for m in mentions["best_scene"]:
            snippet = m[:500] + "..." if len(m) > 500 else m
            keep_parts.append(snippet)

    change_parts = [f"1. **{brief_type.title()}**: Address panel feedback for this chapter."]

    brief = f"# Revision Brief: Chapter {ch} — {title} ({brief_type})\n\n"
    brief += "## PROBLEM\n" + "\n\n".join(problem_parts) + "\n\n"
    brief += "## WHAT TO KEEP\n" + "\n".join(keep_parts) + "\n\n"
    brief += "## WHAT TO CHANGE\n" + "\n".join(change_parts) + "\n\n"
    brief += "## VOICE RULES\n" + "\n".join(f"- {r}" for r in voice_rules) + "\n\n"
    brief += f"## TARGET\n~{wc} words\n"

    return brief


def build_auto_brief() -> tuple[int, str]:
    full_eval_path = latest_full_eval()
    if full_eval_path is None:
        sys.exit("ERROR: no *_full.json found in eval_logs/")

    full_eval = load_json(full_eval_path)
    ch = full_eval.get("weakest_chapter")
    if ch is None:
        sys.exit("ERROR: full eval does not contain 'weakest_chapter'")

    print(f"Auto-detected weakest chapter: {ch}", file=sys.stderr)
    text = chapter_text(ch)
    title = chapter_title(text)
    wc = word_count(text)
    voice_rules = extract_voice_rules()

    problem_parts = [
        f"**Weakest chapter in the novel** (novel score: {full_eval.get('novel_score', '?')}/10)."
    ]
    top_sug = full_eval.get("top_suggestion", "")
    if top_sug:
        problem_parts.append(f"**Top suggestion:** {top_sug}")

    change_parts = []
    if top_sug:
        change_parts.append(f"1. [PRIORITY] {top_sug}")

    brief = f"# Revision Brief: Chapter {ch} — {title} (AUTO-FIX)\n\n"
    brief += "## PROBLEM\n" + "\n".join(problem_parts) + "\n\n"
    brief += "## WHAT TO CHANGE\n" + "\n".join(change_parts) + "\n\n"
    brief += "## VOICE RULES\n" + "\n".join(f"- {r}" for r in voice_rules) + "\n\n"
    brief += f"## TARGET\n~{wc} words\n"

    return ch, brief


def main():
    parser = argparse.ArgumentParser(description="Generate revision briefs")
    parser.add_argument("--panel", type=int, metavar="CH", help="Brief from panel feedback")
    parser.add_argument("--eval", type=int, metavar="CH", help="Brief from eval callouts")
    parser.add_argument("--cuts", type=int, metavar="CH", help="Brief from adversarial cuts")
    parser.add_argument("--auto", action="store_true", help="Auto-detect weakest chapter")
    parser.add_argument("--dry-run", action="store_true", help="Print to stdout without saving")
    args = parser.parse_args()

    modes = sum([args.panel is not None, args.eval is not None,
                 args.cuts is not None, args.auto])
    if modes != 1:
        sys.exit("ERROR: specify exactly one of --panel, --eval, --cuts, --auto")

    if args.panel is not None:
        ch = args.panel
        brief_text = build_panel_brief(ch)
        suffix = "panel"
    elif args.auto:
        ch, brief_text = build_auto_brief()
        suffix = "auto"
    else:
        sys.exit("ERROR: --eval and --cuts not yet implemented, use --panel or --auto")

    if args.dry_run:
        print(brief_text)
        return

    BRIEFS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = BRIEFS_DIR / f"ch{ch:02d}_{suffix}.md"
    out_path.write_text(brief_text, encoding="utf-8")
    print(f"Saved: {out_path}", file=sys.stderr)
    print(f"Chapter: {ch}", file=sys.stderr)


if __name__ == "__main__":
    main()
