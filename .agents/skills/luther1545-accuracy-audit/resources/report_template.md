# Accuracy Audit Report: {{BOOK}} — Chapters {{RANGE}}

- **Book**: `{{BOOK_FOLDER}}` (`{{GERMAN_NAME}}`)
- **Chunk Scope**: Chapters {{RANGE}} ({{CHAPTER_COUNT}} chapters, {{VERSE_COUNT}} verses, {{NOTE_COUNT}} NOTEs, {{XREF_COUNT}} XREFs)
- **Authoritative Sources Audited**:
  - **1545 Wittenberg Print Scans**: Archive.org `bibliagermanica10000vari` pages `n{{PAGE_START}}`–`n{{PAGE_END}}` (cross-checked with `1545-biblia-wittenberg` where needed)
  - **Plain-Text German Source**: `source/{{BOOK_FOLDER}}/chNNN.txt`
  - **English Translation**: `output/{{BOOK_FOLDER}}/chNNN.txt`
- **Compiled File Status**: {{COMPILED_STATUS}}
- **Read-Only Integrity**: {{READONLY_STATUS}}
- **Audit Date**: {{DATE}}

---

## 1. Executive Summary & Mistake Counts

| Layer | Code | Category | Count |
| :--- | :--- | :--- | :---: |
| **Layer 1 (Print vs. Plain Text)** | `P1` | Print Text Corruption in XML/Source | 0 |
| **Layer 1 (Print vs. Plain Text)** | `P2` | Missing / Misplaced Margin Note or XREF | 0 |
| **Layer 2 (German -> English)** | `T1` | Critical Meaning / Lexical / Theological Error | 0 |
| **Layer 2 (German -> English)** | `T2` | Moderate Grammatical / Lexical / NOTE-Mismatch Error | 0 |
| **Discrete Primary Errors (`P1+P2+T1+T2`)** | — | **Core Accuracy Mistakes** | **0** |
| **Layer 2 (Systemic)** | `T3` | ENHG Apocopated Preterite / Tense Inconsistency | 0 |
| **Layer 2 (Systemic)** | `T4` | Minor Consistency / Convention Drift | 0 |
| **All Findings (`P1–P2 + T1–T4`)** | — | **Grand Total** | **0** |

### Chapter-by-Chapter Tally

| Chapter | Scan Pages | Verses | NOTEs | P1 | P2 | T1 | T2 | T3 | T4 | Total |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Ch. {{CH}} | `n{{P1}}`–`n{{P2}}` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

---

## 2. Layer 1 Findings — 1545 Print Scan vs. Plain-Text Source (`P1`, `P2`)

> Every entry below was visually verified on the Archive.org 1545 Hans Lufft JPEG scan (`n{N}_w1800.jpg`).

| # | Location | Cat | Scan Page | 1545 Print Reading | Plain-Text Source (`source/`) | Impact on `output/` | Proposed Source & English Change |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | `ch:v` | `P1` | `nXX` | `...` | `...` | Inherited / Worked around | Source: `...` -> `...`; English: `...` |

---

## 3. Layer 2 Findings — German-to-English Translation Mistakes (`T1`–`T4`)

> Evaluated strictly against `USER_LAW.txt`, `MASTER_INSTRUCTION.txt`, `GLOSSARY.txt`, and 1545 Early New High German usage. No English Bible was consulted.

### Chapter {{CH}}

#### [{{CH}}:{{V}}] (`{{CAT}}`)
- **Luther 1545 German**: `...`
- **Current English**: `...`
- **Proposed Change**: `...`
- **Reason**: ...

---

## 4. Systemic Pattern Rollup

| Pattern | Category | Unique Pattern | Instance Count | Locations | Recommended Global Rule / Fix |
| :--- | :---: | :--- | :---: | :--- | :--- |
| e.g. `erwürgen` -> `"strangle"` | `T1` | `erwürgen` = slay / put to death | 0 | `...` | Replace `"strangle"` with `"slay"` / `"put to death"` (note `GLOSSARY.txt`). |

---

## 5. Verified Print Quirks & Intentional `USER_LAW` Renderings (Not Counted as Mistakes)

- **Verified 1545 Print Quirks**: *(list genuine Hans Lufft 1545 print anomalies confirmed on JPEG scans)*
- **Verified Intentional `USER_LAW` Choices**: *(list literalisms checked and preserved, e.g., `Kasten` = `"chest"`, `Feste` = `"firm structure"`, kept printed names)*

---

## 6. Verification & Read-Only Proof

- **`check.py` Baseline**: `py check.py --book "{{BOOK}}" --range {{RANGE}}` -> `...`
- **`validate-fixes` Check**: All proposed English replacements validated in memory against `check.py` rules (`0` failures).
- **`verify-readonly` Check**: `READ-ONLY VERIFIED` (`0` workspace files added, modified, or deleted).
