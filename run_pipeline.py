#!/usr/bin/env python3
"""
run_pipeline.py — Fully automated novel pipeline orchestrator.

Runs the complete easynoval pipeline from seed concept to finished novel.
Manages state, git commits, evaluation, and retry logic.

Usage:
  python run_pipeline.py                    # run from current state
  python run_pipeline.py --from-scratch     # start fresh from seed.txt
  python run_pipeline.py --phase foundation # run only foundation
  python run_pipeline.py --phase drafting   # run only drafting
  python run_pipeline.py --phase revision   # run only revision
  python run_pipeline.py --phase export     # run only export
  python run_pipeline.py --max-cycles 4     # limit revision cycles
"""

import argparse
import json
import os
import re
import random
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from api import BASE_DIR

import config

# ── Constants ──────────────────────────────────────────────────────
STATE_FILE = BASE_DIR / "state.json"
RESULTS_FILE = BASE_DIR / "results.tsv"
CHAPTERS_DIR = BASE_DIR / "chapters"
BRIEFS_DIR = BASE_DIR / "briefs"
EDIT_LOGS_DIR = BASE_DIR / "edit_logs"
EVAL_LOGS_DIR = BASE_DIR / "eval_logs"

FOUNDATION_THRESHOLD = 7.5
CHAPTER_THRESHOLD = 6.0
MAX_FOUNDATION_ITERS = 20
MAX_CHAPTER_ATTEMPTS = 5
MIN_REVISION_CYCLES = 3
MAX_REVISION_CYCLES = 6
PLATEAU_DELTA = 0.3

PHASE_ORDER = ["foundation", "drafting", "revision", "export"]


# ── State Management ───────────────────────────────────────────────

def load_state() -> dict:
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return default_state()


def default_state() -> dict:
    return {
        "phase": "foundation",
        "current_focus": "planning",
        "iteration": 0,
        "foundation_score": 0.0,
        "lore_score": 0.0,
        "chapters_drafted": 0,
        "chapters_total": 0,
        "novel_score": 0.0,
        "revision_cycle": 0,
        "debts": [],
    }


def save_state(state: dict):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


# ── Logging ────────────────────────────────────────────────────────

def log_result(commit: str, phase: str, score, word_count: int,
               status: str, description: str):
    header = "commit\tphase\tscore\tword_count\tstatus\tdescription\n"
    if not RESULTS_FILE.exists():
        RESULTS_FILE.write_text(header, encoding="utf-8")
    elif RESULTS_FILE.stat().st_size == 0:
        RESULTS_FILE.write_text(header, encoding="utf-8")
    with open(RESULTS_FILE, "a") as f:
        f.write(f"{commit}\t{phase}\t{score}\t{word_count}\t{status}\t{description}\n")


def banner(text: str, char: str = "=", width: int = 60):
    print(f"\n{char * width}")
    print(f"  {text}")
    print(f"{char * width}")


def step(text: str):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"  [{ts}] {text}")


# ── Subprocess Execution ──────────────────────────────────────────

# Track last API call time to rate-limit ourselves
_last_api_time = 0.0
_MIN_API_INTERVAL = 20  # seconds between API calls


def rate_limit_wait():
    """Wait if we've been calling the API too frequently."""
    global _last_api_time
    elapsed = time.time() - _last_api_time
    if elapsed < _MIN_API_INTERVAL:
        wait = _MIN_API_INTERVAL - elapsed
        print(f"    ⏳ Rate-limit delay: {wait:.0f}s...")
        time.sleep(wait)
    _last_api_time = time.time()


def run_tool(cmd: str, timeout: int = 600, check: bool = False) -> subprocess.CompletedProcess:
    step(f"RUN: {cmd}")
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True,
            timeout=timeout, cwd=str(BASE_DIR),
        )
        if result.returncode != 0:
            print(f"    WARN: exit code {result.returncode}")
            stderr_preview = (result.stderr or "")[:300]
            if stderr_preview:
                print(f"    stderr: {stderr_preview}")
        if check and result.returncode != 0:
            raise subprocess.CalledProcessError(result.returncode, cmd,
                                                result.stdout, result.stderr)
        return result
    except subprocess.TimeoutExpired:
        print(f"    ERROR: timed out after {timeout}s")
        fake = subprocess.CompletedProcess(cmd, returncode=-1, stdout="", stderr="TIMEOUT")
        return fake


def uv_run(script: str, timeout: int = 600) -> subprocess.CompletedProcess:
    return run_tool(f"python -u {script}", timeout=timeout)


# ── Direct Gen Functions (bypass subprocess hangs) ────────────────

def direct_gen(gen_module: str, output_path: Path, label: str = "",
               max_retries: int = 5):
    """Import and call a gen module directly, save stdout to file."""
    tag = label or gen_module
    for attempt in range(1, max_retries + 1):
        rate_limit_wait()
        step(f"生成中: {tag} (第{attempt}次尝试)...")
        try:
            # Use subprocess with no capture (avoids pipe hangs)
            import subprocess
            result = subprocess.run(
                f"python -u {gen_module}",
                shell=True, capture_output=True, text=True,
                timeout=600, cwd=str(BASE_DIR),
            )
            if result.returncode == 0 and result.stdout.strip():
                output_path.write_text(result.stdout.strip(), encoding="utf-8")
                print(f"    ✓ Saved to {output_path}")
                return True
            # If failed/timed out, retry
            err = (result.stderr or "")[:200]
            if "TIMEOUT" in err:
                print(f"    ⏳ {tag} 超时")
            else:
                print(f"    ⚠ {tag} 失败 (exit={result.returncode}): {err}")
        except Exception as e:
            print(f"    ⚠ {tag} 异常: {e}")

        if attempt < max_retries:
            backoff = min(40 * (2 ** (attempt - 1)), 180)
            jitter = random.uniform(0, 15)
            total = backoff + jitter
            print(f"    ⏳ {total:.0f}s 后重试...")
            time.sleep(total)
        else:
            print(f"    ✗ {tag} 所有重试均失败")

    return False


# ── Git Operations ─────────────────────────────────────────────────

def git_add_commit(message: str) -> str:
    """Stage all changes and commit. Returns short hash or empty string."""
    run_tool("git add -A")
    result = run_tool(f'git commit -m "{message}"')
    if result.returncode == 0:
        hash_result = run_tool("git rev-parse --short HEAD")
        commit_hash = hash_result.stdout.strip()
        step(f"GIT COMMIT: {commit_hash} — {message}")
        return commit_hash
    else:
        step("GIT: nothing to commit or commit failed")
        return ""


def git_reset_hard(ref: str = "HEAD~1"):
    step(f"GIT RESET: {ref}")
    run_tool(f"git reset --hard {ref}")


# ── Score Parsing ──────────────────────────────────────────────────

def parse_score(stdout: str, key: str = "overall_score") -> float:
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith(f"{key}:"):
            val = line.split(":", 1)[1].strip()
            try:
                return float(val)
            except ValueError:
                continue
    return -1.0


def parse_lore_score(stdout: str) -> float:
    return parse_score(stdout, "lore_score")


def count_words_in_chapters() -> int:
    total = 0
    if CHAPTERS_DIR.exists():
        for f in CHAPTERS_DIR.glob("ch_*.md"):
            total += len(f.read_text(encoding="utf-8").split())
    return total


def count_chapter_files() -> int:
    if not CHAPTERS_DIR.exists():
        return 0
    return len(list(CHAPTERS_DIR.glob("ch_*.md")))


def get_total_chapters(state: dict) -> int:
    if state.get("chapters_total", 0) > 0:
        return state["chapters_total"]
    outline = BASE_DIR / "outline.md"
    if outline.exists():
        text = outline.read_text(encoding="utf-8")
        matches = re.findall(r'###\s*Ch(?:apter)?\s*(\d+)', text)
        if matches:
            return max(int(m) for m in matches)
    return 24


# ── PHASE 1: FOUNDATION ────────────────────────────────────────────

def run_foundation(state: dict) -> dict:
    banner("PHASE 1: FOUNDATION", "=")

    best_score = state.get("foundation_score", 0.0)
    iteration = state.get("iteration", 0)

    for i in range(iteration + 1, MAX_FOUNDATION_ITERS + 1):
        banner(f"Foundation Iteration {i}", "-")
        state["iteration"] = i

        step("Generating world bible...")
        direct_gen("gen_world.py", BASE_DIR / "world.md", label="世界观")

        step("Generating characters...")
        direct_gen("gen_characters.py", BASE_DIR / "characters.md", label="角色")

        step("Generating outline (part 1)...")
        direct_gen("gen_outline.py", BASE_DIR / "outline.md", label="大纲(上)")

        step("Generating outline (part 2)...")
        direct_gen("gen_outline_part2.py", BASE_DIR / "outline.md", label="大纲(下)")

        step("Generating canon...")
        direct_gen("gen_canon.py", BASE_DIR / "canon.md", label="设定集")

        step("Running voice fingerprint...")
        uv_run("voice_fingerprint.py", timeout=600)

        step("Evaluating foundation...")
        eval_result = uv_run("evaluate.py --phase=foundation", timeout=600)
        score = parse_score(eval_result.stdout, "overall_score")
        lore = parse_lore_score(eval_result.stdout)

        step(f"Foundation score: {score}  (lore: {lore}, prev best: {best_score})")

        if score > best_score:
            commit_hash = git_add_commit(
                f"foundation iter {i}: score {score} (lore {lore})")
            log_result(commit_hash, "foundation", score, 0, "keep",
                       f"Iteration {i}: score improved {best_score} -> {score}")
            best_score = score
            state["foundation_score"] = score
            state["lore_score"] = lore
            save_state(state)
        else:
            step(f"Score did not improve ({score} <= {best_score}), discarding")
            git_reset_hard("HEAD")
            log_result("discarded", "foundation", score, 0, "discard",
                       f"Iteration {i}: no improvement ({score} <= {best_score})")

        if best_score >= FOUNDATION_THRESHOLD:
            step(f"Foundation score {best_score} >= {FOUNDATION_THRESHOLD} — PASSED")
            break
    else:
        step(f"WARNING: max iterations ({MAX_FOUNDATION_ITERS}) reached with score {best_score}")

    total = get_total_chapters(state)
    state["chapters_total"] = total
    state["phase"] = "drafting"
    state["current_focus"] = "chapter_drafting"
    save_state(state)

    banner(f"FOUNDATION COMPLETE — score {best_score}, {total} chapters planned")
    return state


# ── PHASE 2: DRAFTING ──────────────────────────────────────────────

def run_drafting(state: dict) -> dict:
    banner("PHASE 2: DRAFTING", "=")

    total = get_total_chapters(state)
    start_chapter = state.get("chapters_drafted", 0) + 1

    CHAPTERS_DIR.mkdir(exist_ok=True)

    for ch in range(start_chapter, total + 1):
        banner(f"Drafting Chapter {ch}/{total}", "-")
        drafted = False

        for attempt in range(1, MAX_CHAPTER_ATTEMPTS + 1):
            step(f"Attempt {attempt}/{MAX_CHAPTER_ATTEMPTS}")

            rate_limit_wait()
            draft_result = uv_run(f"draft_chapter.py {ch}", timeout=600)
            if draft_result.returncode != 0:
                step(f"Draft failed (exit {draft_result.returncode}), retrying...")
                continue

            ch_file = CHAPTERS_DIR / f"ch_{ch:02d}.md"
            if not ch_file.exists() or ch_file.stat().st_size < 100:
                step("Chapter file missing or too short, retrying...")
                continue

            word_count = len(ch_file.read_text(encoding="utf-8").split())
            step(f"Drafted {word_count} words")

            rate_limit_wait()
            eval_result = uv_run(f"evaluate.py --chapter={ch}", timeout=600)
            score = parse_score(eval_result.stdout, "overall_score")
            step(f"Chapter {ch} score: {score}")

            if score >= CHAPTER_THRESHOLD:
                commit_hash = git_add_commit(f"ch{ch:02d}: score {score}, {word_count}w")
                log_result(commit_hash, f"ch{ch:02d}", score, word_count,
                           "keep", f"Chapter {ch} (attempt {attempt})")
                state["chapters_drafted"] = ch
                save_state(state)
                drafted = True
                break
            else:
                step(f"Score {score} < {CHAPTER_THRESHOLD}, discarding attempt")
                log_result("discarded", f"ch{ch:02d}", score, word_count,
                           "discard", f"Chapter {ch} attempt {attempt}")
                if ch_file.exists():
                    run_tool(f"git checkout -- chapters/ch_{ch:02d}.md 2>/dev/null || true")

        if not drafted:
            step(f"WARNING: Chapter {ch} failed all {MAX_CHAPTER_ATTEMPTS} attempts, "
                 f"keeping last attempt and moving on")
            ch_file = CHAPTERS_DIR / f"ch_{ch:02d}.md"
            if ch_file.exists():
                word_count = len(ch_file.read_text(encoding="utf-8").split())
                commit_hash = git_add_commit(
                    f"ch{ch:02d}: best-effort after {MAX_CHAPTER_ATTEMPTS} attempts")
                log_result(commit_hash, f"ch{ch:02d}", "?", word_count,
                           "forced", f"Chapter {ch}: kept after max attempts")
                state["chapters_drafted"] = ch
                save_state(state)

    state["phase"] = "revision"
    state["current_focus"] = "full_novel"
    state["chapters_drafted"] = total
    state["revision_cycle"] = 0
    save_state(state)

    total_words = count_words_in_chapters()
    banner(f"DRAFTING COMPLETE — {total} chapters, {total_words} words")
    return state


# ── PHASE 3: REVISION ──────────────────────────────────────────────

def parse_panel_consensus(panel_path: Path) -> list[dict]:
    if not panel_path.exists():
        return []
    with open(panel_path) as f:
        data = json.load(f)

    items = []
    for d in data.get("disagreements", []):
        items.append({
            "chapter": d.get("chapter", 0),
            "question": d.get("question", ""),
            "flagged_by": d.get("flagged_by", []),
            "count": len(d.get("flagged_by", [])),
        })

    readers = data.get("readers", {})
    chapter_mentions = {}
    for reader_key, answers in readers.items():
        for question in ["momentum_loss", "cut_candidate", "worst_scene",
                         "thinnest_character", "missing_scene"]:
            answer = answers.get(question, "")
            if not isinstance(answer, str):
                continue
            chs = re.findall(r'Ch(?:apter)?\s*(\d+)', answer, re.IGNORECASE)
            for ch_str in chs:
                ch_num = int(ch_str)
                key = (ch_num, question)
                if key not in chapter_mentions:
                    chapter_mentions[key] = {"chapter": ch_num, "question": question,
                                             "flagged_by": [], "count": 0}
                chapter_mentions[key]["flagged_by"].append(reader_key)
                chapter_mentions[key]["count"] += 1

    seen = set()
    for item in items:
        seen.add((item["chapter"], item["question"]))
    for key, item in chapter_mentions.items():
        if key not in seen:
            items.append(item)

    items.sort(key=lambda x: -x["count"])
    seen_chapters = set()
    unique = []
    for item in items:
        if item["chapter"] not in seen_chapters and item["chapter"] > 0:
            seen_chapters.add(item["chapter"])
            unique.append(item)

    return unique[:5]


def run_revision(state: dict, max_cycles: int = MAX_REVISION_CYCLES) -> dict:
    banner("PHASE 3: REVISION", "=")

    BRIEFS_DIR.mkdir(exist_ok=True)
    EDIT_LOGS_DIR.mkdir(exist_ok=True)

    prev_score = state.get("novel_score", 0.0)
    start_cycle = state.get("revision_cycle", 0) + 1
    max_cycles = min(max_cycles, MAX_REVISION_CYCLES)

    for cycle in range(start_cycle, max_cycles + 1):
        banner(f"Revision Cycle {cycle}/{max_cycles}", "-")

        # Step 1: Adversarial editing
        step("Running adversarial editing on all chapters...")
        rate_limit_wait()
        uv_run("adversarial_edit.py all", timeout=900)

        # Step 2: Apply mechanical cuts
        apply_cuts = BASE_DIR / "apply_cuts.py"
        if apply_cuts.exists():
            step("Applying mechanical cuts (OVER-EXPLAIN, REDUNDANT)...")
            run_tool("python -u apply_cuts.py all "
                     "--types OVER-EXPLAIN REDUNDANT --min-fat 15", timeout=300)
        else:
            step("apply_cuts.py not found, skipping mechanical cuts")

        # Step 3: Reader panel
        step("Running reader panel evaluation...")
        rate_limit_wait()
        uv_run("reader_panel.py", timeout=600)

        # Step 4: Parse panel consensus
        panel_path = EDIT_LOGS_DIR / "reader_panel.json"
        consensus_items = parse_panel_consensus(panel_path)

        if consensus_items:
            step(f"Found {len(consensus_items)} consensus items:")
            for item in consensus_items:
                print(f"    Ch {item['chapter']}: {item['question']} "
                      f"(flagged by {item['count']} readers)")
        else:
            step("No strong consensus items found from panel")

        # Step 5: Targeted revisions
        for idx, item in enumerate(consensus_items):
            ch_num = item["chapter"]
            question = item["question"]
            banner(f"  Revising Ch {ch_num} ({question}) [{idx+1}/{len(consensus_items)}]", ".")

            rate_limit_wait()
            pre_eval = uv_run(f"evaluate.py --chapter={ch_num}", timeout=600)
            pre_score = parse_score(pre_eval.stdout, "overall_score")

            brief_file = BRIEFS_DIR / f"ch{ch_num:02d}_cycle{cycle}_{question}.md"
            gen_brief = BASE_DIR / "gen_brief.py"
            if gen_brief.exists():
                step(f"Generating brief for Ch {ch_num}...")
                run_tool(f"python -u gen_brief.py --panel {ch_num}", timeout=300)
                brief_candidates = sorted(
                    BRIEFS_DIR.glob(f"ch{ch_num:02d}*.md"),
                    key=lambda p: p.stat().st_mtime, reverse=True)
                if brief_candidates:
                    brief_file = brief_candidates[0]

            if not brief_file.exists():
                step(f"No brief file found for Ch {ch_num}, skipping")
                continue

            step(f"Revising Ch {ch_num} with brief {brief_file.name}...")
            uv_run(f"gen_revision.py {ch_num} {brief_file}", timeout=600)

            rate_limit_wait()
            post_eval = uv_run(f"evaluate.py --chapter={ch_num}", timeout=600)
            post_score = parse_score(post_eval.stdout, "overall_score")

            ch_file = CHAPTERS_DIR / f"ch_{ch_num:02d}.md"
            word_count = len(ch_file.read_text(encoding="utf-8").split()) if ch_file.exists() else 0

            step(f"Ch {ch_num}: {pre_score} -> {post_score}")

            if post_score >= pre_score:
                commit_hash = git_add_commit(
                    f"revision cycle {cycle}: ch{ch_num:02d} "
                    f"{question} {pre_score}->{post_score}")
                log_result(commit_hash, f"rev-ch{ch_num:02d}", post_score,
                           word_count, "keep",
                           f"Cycle {cycle}: {question} improved {pre_score}->{post_score}")
            else:
                step(f"Revision made it worse ({post_score} < {pre_score}), reverting")
                git_reset_hard("HEAD")
                log_result("reverted", f"rev-ch{ch_num:02d}", post_score,
                           word_count, "discard",
                           f"Cycle {cycle}: {question} regressed {pre_score}->{post_score}")

        # Step 6: Full novel evaluation
        step("Running full novel evaluation...")
        rate_limit_wait()
        full_eval = uv_run("evaluate.py --full", timeout=600)
        novel_score = parse_score(full_eval.stdout, "novel_score")

        if novel_score < 0:
            novel_score = parse_score(full_eval.stdout, "overall_score")

        total_words = count_words_in_chapters()
        step(f"Novel score: {novel_score}  (prev: {prev_score}, words: {total_words})")

        commit_hash = git_add_commit(
            f"revision cycle {cycle} complete: novel_score {novel_score}")
        log_result(commit_hash, f"revision-cycle-{cycle}", novel_score,
                   total_words, "cycle",
                   f"Cycle {cycle}: novel_score {prev_score}->{novel_score}")

        state["novel_score"] = novel_score
        state["revision_cycle"] = cycle
        save_state(state)

        # Step 7: Plateau detection
        if cycle >= MIN_REVISION_CYCLES and abs(novel_score - prev_score) < PLATEAU_DELTA:
            step(f"Plateau detected (delta {abs(novel_score - prev_score):.2f} "
                 f"< {PLATEAU_DELTA}) after {cycle} cycles — stopping")
            break

        prev_score = novel_score

    # Phase 3b: LLM Review Loop
    review_py = BASE_DIR / "review.py"
    if review_py.exists():
        banner("PHASE 3b: LLM REVIEW LOOP", "=")

        max_review_rounds = 4
        for rnd in range(1, max_review_rounds + 1):
            banner(f"Review Round {rnd}/{max_review_rounds}", "-")

            step("Sending manuscript for review...")
            rate_limit_wait()
            review_result = uv_run("review.py --output reviews.md", timeout=900)

            step("Parsing review...")
            parse_result = run_tool("python -u review.py --parse", timeout=60)
            print(parse_result.stdout if parse_result else "")

            review_logs = sorted(
                (EDIT_LOGS_DIR).glob("*_review.json"), reverse=True)

            if review_logs:
                review_data = json.loads(review_logs[0].read_text(encoding="utf-8"))
                stars = review_data.get("stars", 0) or 0
                total_items = review_data.get("total_items", 0)
                major_items = review_data.get("major_items", 0)
                qualified = review_data.get("qualified_items", 0)

                step(f"Stars: {stars}, Items: {total_items} "
                     f"({major_items} major, {qualified} qualified)")

                if stars >= 4.5 and major_items == 0:
                    step("★★★★½ with no major items — novel is ready.")
                    break
                if stars >= 4 and total_items > 0 and qualified / total_items > 0.5:
                    step(f"★{'★' * int(stars)} with majority qualified items — novel is ready.")
                    break

            step(f"Review round {rnd} complete.")

        banner("REVIEW LOOP COMPLETE")

    state["phase"] = "export"
    state["current_focus"] = "export"
    save_state(state)

    banner(f"REVISION COMPLETE — {state.get('revision_cycle', 0)} cycles, "
           f"novel_score {state.get('novel_score', 0)}")
    return state


# ── PHASE 4: EXPORT ────────────────────────────────────────────────

def run_export(state: dict) -> dict:
    banner("PHASE 4: EXPORT", "=")

    # 1. Rebuild outline
    build_outline = BASE_DIR / "build_outline.py"
    if build_outline.exists():
        step("Rebuilding outline from chapters...")
        uv_run("build_outline.py", timeout=300)

    # 2. Build arc summary
    build_arc = BASE_DIR / "build_arc_summary.py"
    if build_arc.exists():
        step("Building arc summary...")
        uv_run("build_arc_summary.py", timeout=300)

    # 3. Concatenate chapters into manuscript.md
    step("Building manuscript.md...")
    manuscript = BASE_DIR / "manuscript.md"
    chapter_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))

    parts = []
    for ch_file in chapter_files:
        text = ch_file.read_text(encoding="utf-8").strip()
        if text:
            parts.append(text)

    if parts:
        manuscript.write_text("\n\n---\n\n".join(parts) + "\n", encoding="utf-8")
        word_count = sum(len(p.split()) for p in parts)
        step(f"Manuscript: {len(parts)} chapters, {word_count} words")
    else:
        step("WARNING: no chapter files found for manuscript")

    # 4. Final commit
    commit_hash = git_add_commit("export: manuscript, outline, arc summary")
    total_words = count_words_in_chapters()
    log_result(commit_hash, "export", state.get("novel_score", "?"),
               total_words, "export", "Final export")

    # 5. Copy output to configurable directory
    step("Copying to output directory...")
    try:
        novel_title = "未命名小说"
        seed_file = BASE_DIR / "seed.txt"
        if seed_file.exists():
            first_line = seed_file.read_text(encoding="utf-8").split("\n")[0].strip()
            for prefix in ["书名：", "书名:", "title:", "Title:"]:
                if first_line.lower().startswith(prefix.lower()):
                    novel_title = first_line[len(prefix):].strip()
                    break
            if novel_title == "未命名小说":
                novel_title = first_line[:30]

        out_dir = config.OUTPUT_DIR / novel_title
        chapters_dir = out_dir / "chapters"
        out_dir.mkdir(parents=True, exist_ok=True)
        chapters_dir.mkdir(parents=True, exist_ok=True)

        chapter_files = sorted(CHAPTERS_DIR.glob("ch_*.md"))
        for ch_file in chapter_files:
            dest = chapters_dir / ch_file.name
            dest.write_text(ch_file.read_text(encoding="utf-8"), encoding="utf-8")
        step(f"  → 章节: {len(chapter_files)} 个 → {chapters_dir}")

        optional = [
            ("world.md", "世界观", config.COPY_WORLD),
            ("characters.md", "角色设定", config.COPY_CHARACTERS),
            ("outline.md", "大纲", config.COPY_OUTLINE),
            ("manuscript.md", "完整合集", config.COPY_MANUSCRIPT),
        ]
        for fname, label, enabled in optional:
            src = BASE_DIR / fname
            if src.exists() and enabled:
                dest = out_dir / fname
                dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
                step(f"  → {label}: {fname}")
        step(f"✅ 输出完成: {out_dir}")
    except Exception as e:
        step(f"⚠️ 输出复制失败: {e}")

    # 6. Generate reader formats (txt, html)
    try:
        make_reader = BASE_DIR / "make_reader.py"
        if make_reader.exists():
            step("Generating reader formats...")
            from make_reader import process_novel
            process_novel(out_dir)
    except Exception as e:
        step(f"⚠️ 阅读格式生成失败: {e}")

    state["phase"] = "complete"
    state["current_focus"] = "done"
    save_state(state)

    banner(f"EXPORT COMPLETE — {len(chapter_files)} chapters, {total_words} words")
    return state


# ── Main Orchestrator ──────────────────────────────────────────────

def run_pipeline(args):
    if args.from_scratch:
        banner("STARTING FROM SCRATCH")
        seed_file = BASE_DIR / "seed.txt"
        if not seed_file.exists():
            print("ERROR: seed.txt not found. Cannot start from scratch without a seed.")
            sys.exit(1)
        state = default_state()
        save_state(state)
    else:
        state = load_state()

    CHAPTERS_DIR.mkdir(exist_ok=True)
    BRIEFS_DIR.mkdir(exist_ok=True)
    EDIT_LOGS_DIR.mkdir(exist_ok=True)
    EVAL_LOGS_DIR.mkdir(exist_ok=True)

    max_cycles = args.max_cycles if args.max_cycles else MAX_REVISION_CYCLES

    if args.phase:
        phases = [args.phase]
    else:
        current = state.get("phase", "foundation")
        if current == "complete":
            print("Pipeline already complete. Use --from-scratch to restart "
                  "or --phase to run a specific phase.")
            return
        try:
            start_idx = PHASE_ORDER.index(current)
        except ValueError:
            start_idx = 0
        phases = PHASE_ORDER[start_idx:]

    banner(f"EASYNOVAL PIPELINE — phases: {', '.join(phases)}")
    print(f"  State: phase={state.get('phase')}, "
          f"foundation_score={state.get('foundation_score', 0)}, "
          f"chapters={state.get('chapters_drafted', 0)}/{state.get('chapters_total', '?')}, "
          f"novel_score={state.get('novel_score', 0)}")

    start_time = datetime.now()

    for phase in phases:
        try:
            if phase == "foundation":
                state = run_foundation(state)
            elif phase == "drafting":
                state = run_drafting(state)
            elif phase == "revision":
                state = run_revision(state, max_cycles=max_cycles)
            elif phase == "export":
                state = run_export(state)
        except KeyboardInterrupt:
            banner("INTERRUPTED — state saved")
            save_state(state)
            sys.exit(130)
        except Exception as e:
            print(f"\n  FATAL ERROR in {phase}: {e}")
            save_state(state)
            raise

    elapsed = datetime.now() - start_time
    hours = elapsed.total_seconds() / 3600

    banner("PIPELINE COMPLETE")
    print(f"  Time:       {hours:.1f} hours")
    print(f"  Phase:      {state.get('phase')}")
    print(f"  Foundation: {state.get('foundation_score', 0)}")
    print(f"  Chapters:   {state.get('chapters_drafted', 0)}/{state.get('chapters_total', '?')}")
    print(f"  Words:      {count_words_in_chapters()}")
    print(f"  Novel:      {state.get('novel_score', 0)}")
    print(f"  Cycles:     {state.get('revision_cycle', 0)}")


def main():
    parser = argparse.ArgumentParser(
        description="easynoval pipeline orchestrator — seed to finished novel",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python run_pipeline.py                    # resume from current state
  python run_pipeline.py --from-scratch      # start fresh from seed.txt
  python run_pipeline.py --phase foundation  # run only foundation
  python run_pipeline.py --phase drafting    # run only drafting
  python run_pipeline.py --phase revision    # run only revision
  python run_pipeline.py --phase export      # run only export
  python run_pipeline.py --max-cycles 4      # limit revision to 4 cycles
""")
    parser.add_argument("--from-scratch", action="store_true",
                        help="Reset state and start from seed.txt")
    parser.add_argument("--phase", choices=PHASE_ORDER,
                        help="Run only a specific phase")
    parser.add_argument("--max-cycles", type=int, default=None,
                        help=f"Maximum revision cycles (default: {MAX_REVISION_CYCLES})")
    args = parser.parse_args()
    run_pipeline(args)


if __name__ == "__main__":
    main()
