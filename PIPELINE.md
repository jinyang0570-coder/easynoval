# easynoval Pipeline Specification

## Phase 1: Foundation

LOOP until foundation_score > 7.5:
  1. Run `python evaluate.py --phase=foundation`
  2. Identify the weakest layer/dimension
  3. Expand or revise that layer's document
  4. git commit
  5. Re-evaluate
  6. Keep/discard based on score improvement

### Layer Stack
```
Layer 5:  voice.md          — HOW we write
Layer 4:  world.md          — WHAT exists
Layer 3:  characters.md     — WHO acts
Layer 2:  outline.md        — WHAT HAPPENS
Layer 1:  chapters/ch_NN.md — THE ACTUAL PROSE
Cross-cutting: canon.md     — WHAT IS TRUE
```

## Phase 2: First Draft

FOR each chapter in outline order:
  LOOP until chapter_score > 6.0 or attempts > 5:
    1. Load context (voice, world, characters, outline, adjacent chapters)
    2. Write chapters/ch_NN.md via draft_chapter.py
    3. Run `python evaluate.py --chapter=NN`
    4. Keep/discard based on score
    5. git commit

## Phase 3: Revision

LOOP (automated cycles):
  1. Adversarial editing on all chapters
  2. Apply mechanical cuts
  3. Reader panel evaluation
  4. Parse panel consensus
  5. Targeted revisions for consensus items
  6. Full novel evaluation
  7. Plateau detection → stop when scores stabilize

Then (LLM review loop):
  - Send full manuscript for dual-persona review
  - Parse actionable items
  - Fix top issues
  - Repeat until reviewer runs out of major items

## Phase 4: Export

1. Rebuild outline from chapters
2. Build arc summary
3. Concatenate manuscript.md
4. Final commit

## Evaluation Dimensions

Foundation: world_depth, character_depth, outline_completeness,
            foreshadowing_balance, internal_consistency

Chapter: voice_adherence, beat_coverage, character_voice,
         plants_seeded, prose_quality, continuity

Full novel: arc_completion, pacing_curve, theme_coherence,
            foreshadowing_resolution, overall_engagement
