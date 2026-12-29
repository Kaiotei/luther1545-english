# Translation Methodology, Models & Tooling

This document explains how the **Luther 1545 (*Letzte Hand*) Direct English Translation Kit** was built, which source texts and AI models were used, what custom audit skill and automated guardrails verify the text, and what policies govern every chapter.

---

## 1. Source Text & Print Authority

- **Electronic German Source:** Public-domain Zefania XML module **`LUT.1545.LH`** (`2012-08-14`, `lutherbibel.net`), also distributed by CrossWire SWORD as **`GerLut1545lh`**, bundled at [`source/_original/LUT.1545.LH.xml`](../source/_original/LUT.1545.LH.xml). It preserves Luther's own **Early New High German (ENHG)** spelling — *not* the later modernized *Bolsinger* / *Canstein* tradition.
- **Higher Authority — 1545 Wittenberg Print Scans:** The printed Hans Lufft 1545 Wittenberg folio outranks the electronic XML. Suspected OCR/transcription errors are visually checked against Archive.org page images:
  - Primary facsimile: `https://archive.org/details/bibliagermanica10000vari` (`page/n{N}_w1800.jpg`)
  - Cross-check copy: `https://archive.org/details/1545-biblia-wittenberg`
- **Reproducible Patch Layer:** Every visually confirmed XML error is recorded with page-image evidence in [`source/_original/print_corrections.json`](../source/_original/print_corrections.json) and applied deterministically by [`prepare_source.py`](../prepare_source.py). Rebuilding `source/` never modifies `output/` or `compiled/`.

---

## 2. Governance Hierarchy & Translation Policies

Every translation and audit decision follows a strict four-tier hierarchy:

1. [`USER_LAW.txt`](../USER_LAW.txt) — supreme authority (direct literal English from Luther's 1545 German; zero English Bibles consulted as source, check, model, or target; truth outranks readability).
2. [`MASTER_INSTRUCTION.txt`](../MASTER_INSTRUCTION.txt) — fixed per-chapter prompt contract and formatting rules (`{chapter}:{verse} {English}`, translated `NOTE:`, verbatim `XREF:`).
3. [`GLOSSARY.txt`](../GLOSSARY.txt) — consistent renderings for key theological and ENHG terms.
4. [`ORTHOGRAPHY.txt`](../ORTHOGRAPHY.txt) — cheat sheet for 1545 ENHG spelling conventions.

### Post-Audit Consistency Policies
During community-readiness review, the project owner approved four corpus-wide policies:
- **Nominative Latin endings (Policy #6b):** Oblique Latin proper-name endings in narrative prose (e.g., `Paulus`, `Barnabas`, `Silas`, `Judas`, `Johannes`, `Marcus`, `Moses` for Latin genitive `Mosi`, `Antiochus`, **`Jhesus`** for `Jhesu`/`Jhesum`, and **`Christ`** for `Christi`/`Christum`/`Christo`) are normalized to nominative/base form across all 76 books; printed `Mose` strictly stays **`Mose`**, and printed `Jesus` / Latin genitive `Jesu` (e.g., Col 4:11, Sir 51:38) stays **`Jesus`**.
- **Anglicized demonyms (Policy #7b):** German demonyms are anglicized cleanly while preserving singular vs. plural accuracy (`Philistine`/`Philistines`, `Levite`/`Levites`, `Egyptian`/`Egyptians`, `Syrian`/`Syrians`, etc.).
- **Retained 1545 German place names (intentional):** **`Egypten`** (`90` chapters / `245` occurrences) and **`Moren` / `Morenland`** (`3` chapters) are deliberately kept in Luther's printed 1545 forms pending scholarly review.
- **Literal German subjunctives (intentional):** Faithful literal renderings of Luther's German subjunctive are preserved over smoothed paraphrases (for example, `Romans 3:28`: *"that a human become righteous"* for *"Das der Mensch gerecht werde"*).
- **Humanity vs. male/husband (Policy #8):** ENHG `Mensch` / `Menschen` is rendered **`human` / `humans`** to preserve Luther's distinction from `Man` / `Menner` (`man` / `men` / `husband`), keeping exempt set phrases (`des menschen Son` → `"the son of man"`).
- **Retained 1545 print forms:** Genuine 1545 print quirks verified on Archive.org scans are preserved verbatim rather than "corrected" (e.g., `1 Corinthians 15:3` `"Christs"`, `Genesis 22:14 NOTE` `"is much more"` for printed *`sit plus valde`*, `Revelation 13:5` `"with it"` for printed *`mit jm`*, and 4 source-printed unmatched parentheses).

---

## 3. Translation Workflow & Models Used

Translation and quality assurance were separated cleanly across two stages:

### Stage A — Chapter-by-Chapter Drafting (Manual 10-Chapter Loop)
- **Tools / Models:** **Claude / Kilo Code / Grok chat**, following [`MANUAL_WORKFLOW.txt`](../MANUAL_WORKFLOW.txt) (10 chapters per batch, working order: Genesis → New Testament → Exodus–Malachi → Apocrypha).
- **Per-batch loop:**
  1. Read the German chapter from `source/<book>/chNNN.txt`.
  2. Translate directly into `output/<book>/chNNN.txt` using `USER_LAW.txt`, `MASTER_INSTRUCTION.txt`, and `GLOSSARY.txt`.
  3. Gate every batch with `py check.py` and fix every failure.
  4. Resolve recurring terminology with `py concord.py`.
  5. Log rendering decisions, divine-name notes, and printed slips in [`logs/`](../logs/).
- **Optional API runner:** [`translate.py`](../translate.py) (configured in [`config.json`](../config.json) for xAI `grok-4.3`) is included in the kit for anyone wishing to reproduce or adapt the workflow programmatically; see [`API_NOTES.txt`](../API_NOTES.txt).

### Stage B — Multi-Pass Auditing, 1545 Scan Verification & Remediation
- **Tools / Models:** **Gemini / Antigravity**, running the custom read-only [`luther1545-accuracy-audit`](../.agents/skills/luther1545-accuracy-audit/SKILL.md) skill, whole-corpus Python sweep scripts, parallel stratified line-by-line subagent auditors, and direct visual inspection of Hans Lufft 1545 Wittenberg JPEG scans (`bibliagermanica10000vari`).
- Every audit pass ran **strictly read-only** (proven by SHA-256 workspace snapshots before and after) until the owner reviewed the categorized error report and approved exact changes.

---

## 4. Custom Audit Skill Created & Used

This repository includes the custom agent skill created specifically for verifying Luther 1545 English:

- **Location:** [`.agents/skills/luther1545-accuracy-audit/`](../.agents/skills/luther1545-accuracy-audit/)
- **Key Files:**
  - [`SKILL.md`](../.agents/skills/luther1545-accuracy-audit/SKILL.md) — non-negotiable invariants & 5-stage chunk workflow
  - [`scripts/audit_pipeline.py`](../.agents/skills/luther1545-accuracy-audit/scripts/audit_pipeline.py) — CLI implementing:
    - `snapshot` & `verify-readonly` (SHA-256 tamper protection)
    - `page-map` (maps book/chapter ranges to Archive.org `bibliagermanica10000vari` page numbers)
    - `prescan` (automated detection of XML suspects, Latin notes, ENHG false friends, mixed apocopated preterites, untranslated German tokens, verse-vs-NOTE lexical mismatches, and convention drift)
    - `fetch-scans` (downloads `n{N}_w1800.jpg` page scans into an external cache directory)
    - `validate-fixes` (validates proposed English replacements in memory against `check.py` without touching workspace files)
  - [`scripts/test_audit_pipeline.py`](../.agents/skills/luther1545-accuracy-audit/scripts/test_audit_pipeline.py) — isolated unit tests covering every detector, tamper detection, page mapping, and in-memory validation
  - [`references/taxonomy_and_rubric.md`](../.agents/skills/luther1545-accuracy-audit/references/taxonomy_and_rubric.md) — non-double-counting error taxonomy (`P1`, `P2`, `T1`–`T4`)
  - [`references/enhg_pitfalls.md`](../.agents/skills/luther1545-accuracy-audit/references/enhg_pitfalls.md) — catalog of 1545 ENHG false friends, apocopated weak preterites, and Fraktur/Antiqua XML OCR traps
  - [`resources/report_template.md`](../.agents/skills/luther1545-accuracy-audit/resources/report_template.md) — standardized chunk report format

---

## 5. Automated Kit Guardrails (`check.py` & `rules.json`)

Every chapter in `output/` must pass [`check.py`](../check.py) (which exits non-zero on any failure) before [`compile.py`](../compile.py) includes it in compiled editions.

| Rule / Check | Enforcement |
| :--- | :--- |
| Structure & alignment | Exact verse numbers, no duplicates/empties/preamble, exact `NOTE` count, verbatim `XREF` lines |
| `allein / alleine / alleyn` | Must render `"alone"` |
| Divine name distinction | `HERR / HERRN / HERRE / HERr / HERrn` → `LORD`; `LORD` forbidden where German only has `HErr / Herr` |
| Modern English register | Blocks archaic `thee`, `thou`, `ye`, `hath`, `doth`, `saith`, etc. |
| Untranslated German | Blocks leftover old-spelling German tokens (`vnd`, `jr`, `nicht`, `Gott`, `HErr`, etc.) |
| `busse-not-penance` | `Busse` is never `"penance"` |
| `gnade-not-favor` | `Gnade` is never `"favor"` (unless `Huld` is also present) |
| `justify-only-for-rechtfertigen` | `"justif*"` allowed only where German has `rechtfertig*` |
| `church-only-for-kirche` | `"church"` allowed only where German has `kirch*` |
| `heiland-savior` | `Heiland` must render `"Savior"` / `"Saviors"` |
| `names-as-printed` & `names-as-printed-jhesus` | Preserves `Dauid`, `Jsaias`, `Elias`, `Jhesus` |
| `anbeten-worship-not-pray` | ENHG `anbeten` is `"worship"`, never `"pray"` |
| `geschichten-events-not-stories` | ENHG `Geschichte(n)` is `"event(s)"`, never `"story/stories"` |
| `mose-as-printed` | Printed `Mose` stays `"Mose"` (allows `"Moses"` only for printed `Moses`/`Mosi`) |
| `steupen-flog-not-dust` | ENHG `steupen / gesteupt` is `"flog / scourge / beat"`, never `"dust / dusted"` |

See [`tests/`](../tests/) (`33` unit tests) and [`concord.py`](../concord.py) for full tooling coverage.
