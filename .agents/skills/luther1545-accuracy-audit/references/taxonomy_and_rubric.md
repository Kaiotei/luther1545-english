# Luther 1545 Accuracy Audit — Taxonomy & Counting Rubric

All audits under this skill are **strictly read-only** and evaluate the text through a **three-way comparison**:
1. **1545 Wittenberg Print Scans** (Archive.org `bibliagermanica10000vari` JPEGs, cross-checked with `1545-biblia-wittenberg`),
2. **Plain-Text German Source** (`source/<book>/chNNN.txt`), and
3. **English Translation** (`output/<book>/chNNN.txt`).

Evaluation authority follows `USER_LAW.txt` > `MASTER_INSTRUCTION.txt` > `GLOSSARY.txt` > `ORTHOGRAPHY.txt`. **Never** consult, compare against, or conform to any English Bible (KJV, ESV, NIV, etc.).

---

## Layer 1 — 1545 Print Scan vs. Plain-Text Source (`PRINT`)

| Code | Name | Definition | Required Evidence |
| :--- | :--- | :--- | :--- |
| **P1** | Print Text Corruption in XML/Source | A word, letter, numeral, or phrase in `source/` differs from the visually verified 1545 Hans Lufft print (e.g., OCR/XML typo in German verse body or Latin/German `NOTE`). Must state whether `output/` **inherited the corruption** or **silently worked around it**. | Archive.org scan page `n{N}` visually inspected via `read_file` (plus `1545-biblia-wittenberg` cross-check if smudged). |
| **P2** | Missing / Misplaced Margin Note or XREF | A margin gloss, caption, or `XREF` visible on the 1545 print page is omitted from or misaligned in `source/` (beyond entries already restored in `source/_original/print_corrections.json`). | Archive.org scan page `n{N}` visually inspected. |

### Not Counted as Layer 1 Errors
- **Verified Print Quirks**: Genuine printer's quirks/typos present on the 1545 Hans Lufft page itself (for example, Genesis 47:28 caption printing `174` while the text prints `147`, or `1 Sam 23:21` `HERRRN`, or `1 Cor 15:3` `Christs`). Per `README.txt`, these stay as printed and are logged separately under **Verified Print Quirks**, not counted as errors.

---

## Layer 2 — German-to-English Translation Mistakes (`TRANS`)

| Code | Name | Definition | Examples |
| :--- | :--- | :--- | :--- |
| **T1** | Critical Meaning / Lexical Error | ENHG false friend or mistranslation altering core sense; wrong Latin translation in a `NOTE`; reversed or distorted clause logic; dropped or added clause/negation; `USER_LAW` / `GLOSSARY` theological violation (`allein` dropped, wrong `HERR`/`Herr` distinction, `anbeten` -> `"pray"`, `Gnade` -> `"favor"`, `gerecht werden` -> `"justified"`). | `erwürgen` -> `"strangle"` (actually slay/kill); `Geschichten` -> `"stories"` (actually events/happenings); `angebetet` -> `"prayed"` (actually worshiped). |
| **T2** | Moderate Grammatical / Accuracy Error | Wrong grammatical number, case, subject, or referent; lost singular/plural distinction; untranslated German common noun or demonym; or direct lexical contradiction between a verse and its own `NOTE` caption. | Gen 1:26 plural `Menschen ... Die` rendered singular `"man"`; Gen 22:19 singular `wonet` lost; Gen 22:21 `"the Syrer"` left untranslated; Gen 1:11 `Kraut` = `"plants"` vs NOTE `"Herb"`. |
| **T3** | ENHG Preterite / Tense Inconsistency | Early New High German apocopated weak preterite (`machet`, `bawet`, `scheidet`, `nennet`, `schwebet`, `heiliget`, `pflantzet`, `setzet`, etc.) rendered in present tense inconsistently alongside past-tense verbs in narrative contexts. | Gen 22:9 `"Abraham builds an altar there, and laid the wood on it, and bound..."`. |
| **T4** | Minor Consistency / Convention Drift | Personal name spelling drift away from Luther's printed spelling; earlier-chapter glossary drift (e.g., `Mensch` -> `"man"` prior to `GLOSSARY.txt` `"human"`); or minor punctuation/casing slips that slightly blur Luther's sentence logic without falsifying meaning. | Gen 50:26 `"Moses"` where source prints `Mose`. |

### Not Counted as Layer 2 Errors
- **Verified Intentional `USER_LAW` Literalisms**: Unidiomatic or non-traditional English spellings/renderings deliberately mandated by `USER_LAW.txt`, `MASTER_INSTRUCTION.txt`, `GLOSSARY.txt`, or per-book log decisions (e.g., `Kasten` = `"chest"`, `Feste` = `"firm structure"`, `gegen dem morgen` = `"toward the morning"`, `Menlin vnd Frewlin` = `"a male and a female"`, `Mennin` kept, printed personal name forms like `Jsaac`, `Heua`, `Dauid`, `Vz`, `Vr`, `BerSaba`/`BerSeba`, and verse-by-verse printed variants).

---

## Counting & Non-Double-Counting Rules

1. **One Count per Distinct Instance**: Count each discrete issue once at its specific `chapter:verse` (or `chapter:verse NOTE #k`). If two separate mistakes occur in the same verse (e.g., one `T1` false friend and one `T3` tense mix), count each in its own category.
2. **No `P1`/`T1` Double-Counting**: If an English error exists *solely* because the translator faithfully translated an XML typo (`P1`), count it once under `P1` and record its English impact (`"inherited P1"`)—do **not** also count it under `T1`, unless the translator added an independent mistranslation on top of the typo.
3. **Systemic Rollup**: For recurring patterns (`T3` ENHG preterites, `T4` `Mensch` -> `"man"`, or repeated `erwürgen` -> `"strangle"`), always report **both**:
   - **Discrete Primary Total**: `P1 + P2 + T1 + T2`
   - **Full Total (including systemic `T3` + `T4`)**: `P1 + P2 + T1 + T2 + T3 + T4`
   - Plus a **Unique Pattern Count** in the Systemic Pattern Rollup table so the user sees both exact instance totals and underlying root causes.
