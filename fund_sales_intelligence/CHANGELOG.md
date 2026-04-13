# CHANGELOG — fund_sales_intelligence

Compact per-session log. One to two lines per item. Topics grouped by section.

---

## Presentation Overhaul

| Date | Status | Item |
|------|--------|------|
| 2026-04-09 | DONE | Rewrote `PRESENTATION_SPEAKER_NOTES.md` — 15-slide aligned, SHORT/EXPANDED/IF ASKED per slide, all AUM refs removed, 5 pushback Q&A scripts |
| 2026-04-09 | DONE | Created `update_speaker_notes.py` — embeds notes into `presentation.pptx` (20-slide) and `mutual_fund_sales_readout.pptx` via XML |
| 2026-04-09 | DONE | Created `update_readout_deck.py` — per-slide legend boxes, AUM→sales text fixes, color fix (slide 2 #AAB8CC→#C8D8EC), subtitle adds (slide 1), fixes (slides 5, 9), notes all 15 slides |
| 2026-04-09 | DONE | Updated `PIPELINE_GUIDE.md` — deliverables table, overhaul section, pre-interview checklist |
| 2026-04-09 | DONE | Slide 1 repositioned: `s1_subtitle` T=4.85", `s1_context` T=5.40" — clear of existing title/subtitle boxes |
| 2026-04-09 | DONE | All legend font raised to 9pt (was 7pt); `enforce_min_font(slide, 9)` applied every slide; footer 8pt bumped to 9pt |
| 2026-04-13 | DONE | **Layout contract**: content zone ends T=5.00", legends start T=5.10". Resized 14 shapes in `build_report.py` (images H=5.5"→3.9", text panels H=5.5"→3.4", tables H=5.7"→3.9"). Eliminated all 8 legend-over-content overlaps. |
| 2026-04-13 | DONE | **Plain-English legend rewrite**: all 14 legends rewritten. Every abbreviation spelled out (IBD, Wirehouse, Muni Bonds, Zero-Sales Target, bps, pp, dbt, shelf placement, etc). HOW TO READ sections explain chart mechanics. |
| 2026-04-13 | DONE | **Legend positions standardized**: all 14 legends start at T=5.10" with heights 1.20"–1.60" based on line count. Max bottom = 6.70" (above 7.15" footer). |
| 2026-04-13 | DONE | Copied `PRESENTATION_SPEAKER_NOTES.md` to `outputs/reports/` for easy retrieval alongside the .pptx |

---

## Bug Fixes — update_readout_deck.py

| Date | Status | Item |
|------|--------|------|
| 2026-04-09 | FIXED | **Slide 1 overlap**: `s1_subtitle` at T=2.20" inside existing title box. Moved to T=4.85". |
| 2026-04-09 | FIXED | **Idempotency**: unconditional shape adds created duplicates on re-run. Named shapes + `_shape_exists()` guard. |
| 2026-04-09 | FIXED | **OOXML fill violation**: `add_textbox()` inserts `noFill`; code appended `solidFill` creating two fills (schema violation). Fix: remove existing fills before inserting. |
| 2026-04-09 | FIXED | **7pt/8pt fonts**: raised `add_legend` default to 9pt, `enforce_min_font` catches all remaining sub-9pt text. |
| 2026-04-13 | FIXED | **Legend-over-content overlaps on 8 slides** (6,7,8,9,10,12,13,14): legends placed at T=4.90"–5.20" over images ending at T=5.60"–7.10". Root cause: no layout contract between `build_report.py` and `update_readout_deck.py`. Fix: enforced content→T=5.00" / legend→T=5.10" split in both scripts. |
| 2026-04-13 | FIXED | Unused imports (`Inches`, `PP_ALIGN`) removed from `update_readout_deck.py`. |

---

## Diagnostic Tooling

| Date | Status | Item |
|------|--------|------|
| 2026-04-09 | DONE | Created `outputs/reports/debug_pptx.py` — shape listing, duplicate names, spPr XML, OOXML fill check, notes validation |

---

## Pipeline / Data

| Date | Status | Item |
|------|--------|------|
| (prior) | DONE | Full Raw→Bronze→Silver→Gold→dbt pipeline built and passing (30/30 tests) |
| (prior) | DONE | `build_report.py` generates 7 PNG figures + 15-slide `mutual_fund_sales_readout.pptx` deterministically |
| 2026-04-13 | VERIFIED | Stage reconciliation: 1,753,349 rows raw→bronze→silver (delta=0). Gold aggregates to 71 territory rows. Client sum $5.66B identical at all stages. Opportunity sum differs by $0.00002 at gold (float64 summation order, 10^-16 relative). 100% retention confirmed. |

---

## Round 5 — HOW TO READ Formatting + Slide 12/13 Clearance

| Date | Status | Item |
|------|--------|------|
| 2026-04-09 | DONE | **HOW TO READ bold section**: `add_legend()` now tracks `_in_how_to` flag — all lines from HOW TO READ / THE PARADOX / KEY FINDING / IMPLICATION / WHAT THIS PROVES onward are bold navy. |
| 2026-04-09 | DONE | **HOW TO READ blank separator**: `add_legend()` auto-inserts a blank paragraph before the HOW TO READ section starts (visual separation from KEY TERMS block, no changes to legend strings needed). |
| 2026-04-09 | DONE | **Legend heights increased** for all slides with HOW TO READ sections (+0.10"–0.15" to accommodate blank separator line): S5→1.50", S7→1.50", S8→1.60", S9→1.60", S10→1.50", S12→1.35", S13→1.50", S14→1.55". |
| 2026-04-09 | DONE | **Slide 12 content clearance**: table H=3.3"→3.0" and text panel H=3.3"→3.0" in `build_report.py` (bottom at T=4.70", 0.40" gap before legend). |
| 2026-04-09 | DONE | **Slide 13 content clearance**: scatter image H=3.9"→3.5" in `build_report.py` (bottom at T=4.60", 0.50" gap before legend). |
| 2026-04-09 | DONE | Added `_shrink_slide_content(slide, max_bottom_in)` to `update_readout_deck.py` — safety net that shrinks any oversized content on slides 12/13 even if `build_report.py` is re-run with old code. |
| 2026-04-09 | VERIFIED | Diagnostic: 0 issues (0 overlaps, 0 fill violations, 0 duplicate shapes, 0 notes errors). |

---

## Known Issues / To Do

| Priority | Item |
|----------|------|
| LOW | `update_readout_deck.py` print messages ("added legend + notes") fire even when shapes skipped on re-run — cosmetic only |
