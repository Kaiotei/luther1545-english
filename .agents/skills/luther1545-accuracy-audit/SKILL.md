---
name: luther1545-accuracy-audit
description: >-
  Read-only, chunked three-way accuracy audit pipeline for Martin Luther's 1545
  (Letzte Hand) English translation kit. Use when auditing any book or chapter
  range against the Archive.org 1545 Wittenberg JPEG scans and the plain-text
  German source without modifying translation files, producing categorized
  mistake counts and USER_LAW-compliant proposed changes.
---

# Luther 1545 Accuracy Audit Pipeline

Audits any book or chapter chunk of the Luther 1545 English translation through a **strictly read-only, three-way comparison**:
1. **1545 Wittenberg Print JPEGs** (`bibliagermanica10000vari` / `1545-biblia-wittenberg` on Archive.org)
2. **Plain-Text German Source** (`source/<book>/chNNN.txt`)
3. **English Translation** (`output/<book>/chNNN.txt`)

## Non-Negotiable Invariants

1. **Strictly Read-Only**: Never edit, overwrite, or delete files in `source/`, `output/`, `compiled/`, `logs/`, or root kit scripts. Always put snapshots, scan caches, and intermediate JSON inside your conversation artifact scratch directory (`<ArtifactDir>/scratch/`).
2. **`USER_LAW.txt` Authority**: Judge accuracy strictly against Luther's 1545 German (`USER_LAW.txt` > `MASTER_INSTRUCTION.txt` > `GLOSSARY.txt` > `ORTHOGRAPHY.txt`). Never consult or conform to any English Bible.
3. **Visual JPEG Verification**: Never confirm a `P1` or `P2` source/print claim from Archive.org OCR alone. Fetch the `n{N}_w1800.jpg` page image via `audit_pipeline.py fetch-scans` and inspect the Fraktur/Antiqua print directly via `read_file`. Cross-check `1545-biblia-wittenberg` if any glyph is smudged.
4. **Target `output/`, Not `compiled/`**: Always audit `output/<book>/chNNN.txt`, and verify `compiled/books/` is current rather than assuming it reflects the latest edits.

## References & Templates

- Mistake taxonomy & counting rules: [taxonomy_and_rubric.md](./references/taxonomy_and_rubric.md)
- 1545 ENHG false friends, preterites & XML traps: [enhg_pitfalls.md](./references/enhg_pitfalls.md)
- Chunk report format: [report_template.md](./resources/report_template.md)
- Pipeline CLI: [audit_pipeline.py](./scripts/audit_pipeline.py)

## Standard Chunk Workflow (10 Chapters per Chunk)

Default chunking for Genesis is 5 chunks (`1-10`, `11-20`, `21-30`, `31-40`, `41-50`) followed by a Master Summary. Adjust `--range` as needed.

### Stage 0 — Baseline Read-Only Snapshot
```powershell
$scratch = "<ArtifactDir>\scratch\audit_<book>_<range>"
py .agents\skills\luther1545-accuracy-audit\scripts\audit_pipeline.py snapshot --book Genesis --range 1-10 --out "$scratch\snap.json"
```

### Stage 1 — Automated Pre-Scan & Page Mapping
```powershell
py .agents\skills\luther1545-accuracy-audit\scripts\audit_pipeline.py page-map --book Genesis --range 1-10
py .agents\skills\luther1545-accuracy-audit\scripts\audit_pipeline.py prescan --book Genesis --range 1-10 --json "$scratch\prescan.json"
```
Review every flagged `XML_SOURCE_SUSPECT`, `LATIN_NOTE`, `ENHG_FALSE_FRIEND`, `MIXED_ENHG_PRETERITE`, `UNTRANSLATED_GERMAN_TOKEN`, `VERSE_NOTE_LEXICAL_MISMATCH`, and `CONVENTION_DRIFT`.

### Stage 2 — Fetch & Visually Inspect 1545 JPEG Scans
Fetch the scan pages covering suspect lines, margin notes, or chapter boundaries:
```powershell
py .agents\skills\luther1545-accuracy-audit\scripts\audit_pipeline.py fetch-scans --pages 22-32 --cache-dir "$scratch"
```
Inspect downloaded JPEGs directly with `read_file`. If a character is unclear, fetch the same region from `--source 1545-biblia-wittenberg`.

### Stage 3 — Line-by-Line Linguistic Audit & Fix Validation
Automated heuristics only catch known patterns; **read every verse, `NOTE`, and `XREF` line in the chunk** side-by-side (`source/` vs `output/`) to catch subtle clause drops, wrong subjects/numbers, idiom slips, or untranslated words.

Save proposed English replacements to `$scratch\proposed_fixes.json` (`[{"chapter": 22, "verse": 5, "note": null, "proposed_english": "..."}]`) and validate in memory against `check.py`:
```powershell
py .agents\skills\luther1545-accuracy-audit\scripts\audit_pipeline.py validate-fixes --book Genesis --fixes "$scratch\proposed_fixes.json"
```

### Stage 4 — Report & Read-Only Integrity Check
Produce the chunk accuracy report following [report_template.md](./resources/report_template.md) with exact `P1`, `P2`, `T1`, `T2`, `T3`, `T4` counts and every proposed change, then prove zero workspace files changed:
```powershell
py .agents\skills\luther1545-accuracy-audit\scripts\audit_pipeline.py verify-readonly --snapshot "$scratch\snap.json"
```
