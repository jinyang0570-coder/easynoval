#!/usr/bin/env python3
"""Batch draft chapters with quick slop fix and spot-check evals."""
import subprocess
import sys
import re
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent


def run(cmd, timeout=600):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr, r.returncode


def slop_check(ch):
    out, _ = run(f'uv run python -c "from evaluate import slop_score, load_file; '
                 f'import json; r=slop_score(load_file(\'chapters/ch_{ch:02d}.md\')); '
                 f'print(json.dumps(r))"')
    return json.loads(out.strip())


def pattern_check(ch):
    out, _ = run(f"grep -c 'He did not\\|He had not' chapters/ch_{ch:02d}.md")
    didnot = int(out.strip()) if out.strip().isdigit() else 0
    out, _ = run(f"grep -c 'He thought about\\|He thought of' chapters/ch_{ch:02d}.md")
    thought = int(out.strip()) if out.strip().isdigit() else 0
    out, _ = run(f"wc -w < chapters/ch_{ch:02d}.md")
    words = int(out.strip())
    return words, didnot, thought


def spot_eval(ch):
    out, rc = run(f'uv run python evaluate.py --chapter={ch}', timeout=300)
    m_overall = re.search(r'overall_score: ([\d.]+)', out)
    m_raw = re.search(r'raw_judge_score: (\d+)', out)
    if m_overall and m_raw:
        return float(m_overall.group(1)), int(m_raw.group(1))
    return None, None


def main():
    # Parse chapter range
    if len(sys.argv) > 1:
        try:
            start, end = sys.argv[1].split('-')
            chapters = list(range(int(start), int(end) + 1))
        except ValueError:
            chapters = [int(sys.argv[1])]
    else:
        # Default: all chapters 1-24
        chapters = list(range(1, 25))

    spot_check_chapters = {13, 17, 20, 24}
    results = []

    for ch in chapters:
        print(f"\n{'='*50}")
        print(f"DRAFTING CH {ch}")
        print(f"{'='*50}")

        out, rc = run(f'uv run python draft_chapter.py {ch}')
        if rc != 0:
            print(f"  DRAFT FAILED: {out[:200]}")
            results.append((ch, 0, 0, "FAILED"))
            continue

        words, didnot, thought = pattern_check(ch)
        slop = slop_check(ch)

        print(f"  Words: {words}")
        print(f"  Slop penalty: {slop['slop_penalty']}")
        print(f"  Tier1: {len(slop['tier1_hits'])}  "
              f"Fiction: {len(slop['fiction_ai_tells'])}  "
              f"Telling: {slop['telling_violations']}")
        print(f"  Patterns: didnot={didnot} thought={thought}")

        score = None
        if ch in spot_check_chapters:
            print(f"  === SPOT-CHECK EVAL ===")
            score, raw = spot_eval(ch)
            if score is not None:
                print(f"  Score: {score} (raw {raw})")
                if score < 6.0:
                    print(f"  *** BELOW THRESHOLD -- flagging for retry ***")
            else:
                print(f"  Eval parse failed")

        results.append((ch, words, slop['slop_penalty'], score))

    print(f"\n\n{'='*60}")
    print("BATCH DRAFTING COMPLETE")
    print(f"{'='*60}")
    total_words = 0
    for ch, words, penalty, score in results:
        status = f"score={score}" if score else "drafted"
        print(f"  Ch {ch:2d}: {words:5d}w  slop={penalty:.1f}  {status}")
        total_words += words
    print(f"\n  Total new words: {total_words}")
    print(f"  Chapters drafted: {len([r for r in results if r[1] > 0])}")


if __name__ == "__main__":
    main()
