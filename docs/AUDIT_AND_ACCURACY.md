# Multi-Pass Accuracy Audits & QA Scorecard

Before public release, the completed **76-book / 1,338-chapter / 35,764-verse** translation underwent **two full, strictly read-only audit rounds** followed by targeted remediation, rule hardening, test updates, and full recompilation.

---

## 1. Four-Pass Audit Architecture

```mermaid
flowchart TD
    P0["Pass 0: Read-Only SHA-256 Snapshot\n(All 76 books: source/, output/, logs/, compiled/)"]
    P1["Pass 1: Whole-Corpus Automated Sweep\n(100% of 1,338 chapters / 35,764 verses)"]
    P1A["check.py ratio warnings\n+ Number parity"]
    P1B["Expanded ENHG false friends\n+ Glossary & Name drift"]
    P1C["XML/OCR suspects + Latin NOTEs\n+ Verse-vs-NOTE mismatches"]
    P2["Pass 2: Targeted & Stratified Deep Spot-Check\n(Side-by-side source/ vs output/ reading)"]
    P2A["Pool A (Targeted):\nHighest-risk flagged verses/chapters"]
    P2B["Pool B (24 chs) & Pool C (17 chs):\n41 chapters read line-by-line"]
    P3["Pass 3: Hybrid 1545 Print JPEG Verification\n(Archive.org n{N}_w1800.jpg for P1/P2 suspects)"]
    P4["Pass 4: In-Memory Fix Validation & Decision Ledger\n(validate-fixes + verify-readonly + Rebuild)"]

    P0 --> P1
    P1 --> P1A & P1B & P1C
    P1A & P1B & P1C --> P2
    P2 --> P2A & P2B
    P2A & P2B --> P3
    P3 --> P4
```

### Non-Double-Counting Error Taxonomy

| Code | Layer | Meaning |
| :--- | :--- | :--- |
| **`P1`** | Print vs. XML (`source/`) | OCR/transcription corruption in `LUT.1545.LH.xml` confirmed visually against a Hans Lufft 1545 scan |
| **`P2`** | Print vs. XML (`source/`) | Missing or misplaced margin `NOTE` or `XREF` confirmed visually against a 1545 scan |
| **`T1`** | German → English | Critical meaning, lexical, or theological error (e.g., ENHG false friend, omitted clause) |
| **`T2`** | German → English | Moderate grammatical, nuance, idiom, or verse-vs-NOTE alignment error |
| **`T3`** | German → English | ENHG apocopated weak preterite rendered in present tense / mixed narrative tense |
| **`T4`** | German → English | Minor consistency, orthography, punctuation, or convention drift |
| **`R`** | Post-edit regression | Issue introduced by a corpus-wide mechanical replacement pass (tracked separately so bulk-edit defects are 100% caught) |

---

## 2. Summary of Completed Audit Rounds

### Round 1 — Whole-Corpus 4-Pass Audit (`2026-12-28`)
- **Automated coverage:** 100% of `76` books, `1,338` chapters, `35,764` verses, `3,671` `NOTE`s, `2,334`→`2,335` `XREF`s.
- **Line-by-line deep audit (Pool B):** **24 stratified chapters** across all 8 sections (Pentateuch, History, Wisdom/Poetry, Major Prophets, Minor Prophets, Gospels/Acts, Epistles/Revelation, Apocrypha).
- **1545 Wittenberg scan verification:** Visually inspected Archive.org JPEGs (`bibliagermanica10000vari`) and added **11 confirmed entries** to [`print_corrections.json`](../source/_original/print_corrections.json):
  - 10 `P1` XML/OCR fixes: `Gen 21:1`, `Gen 22:10`, `Gen 24:27`, `Gen 27:28`, `Gen 28:11`, `Gen 37:2`, `Isa 28:19`, `Ezek 30:22`, `Ezek 37:5`, `Luke 2:37`.
  - 1 `P2` missing cross-reference: `Gen 22:21` (`XREF: Hiob.1.32`).
  - **Verified genuine 1545 print quirks kept verbatim (not XML errors):** `Gen 22:14 NOTE#1` (*`sit plus valde`*), `Rom 3:3` (*`jrer vnglaube`*), `Gal 2:3` (*`beschneiten`*), `Gal 2:11` (*`Antiochan`*), `Gal 2:17 NOTE` (*`dienst ampt/`*), `Heb 11:6` (*`vmmüglich`*), `Rev 13:1` (*`sieben Kronen`*), `Rev 13:5` (*`mit jm`* — confirmed omitted `"with it"` was a real `T1`, now restored), `Rev 13:10 XREF` (*`Ebre. 13.`*).
- **Remediation applied:**
  - Global `T1` false-friend fixes: `57` unambiguous `(er)würg* → slay/slain/slaughter/slew` (not `"strangle"`), `12` `Geschichte(n) → event(s)` (not `"story/stories"`), `7` `anbeten → worship` (not `"pray"`), `4` `Anfechtung → spiritual trial` (not `"temptation"`).
  - Global demonym anglicization (`1,661` occurrences across `318` files) and unambiguous `Mensch(en) → human(s)` sweep (`188` lines across `115` files).
  - Enforced guardrails added to [`rules.json`](../rules.json) and [`GLOSSARY.txt`](../GLOSSARY.txt).

### Round 2 — Pre-Publication Final Audit (`2026-12-28`)
- **Read-only integrity:** `2,940` workspace files SHA-256 snapshotted before and verified unchanged afterward.
- **Line-by-line showcase audit (Pool C):** **17 fresh high-traffic chapters** (zero overlap with Pool B) — `Gen 2`, `Gen 3`, `Exod 20`, `1 Sam 17`, `Job 1`, `Ps 23`, `Ps 51`, `Eccl 3`, `Isa 53`, `John 1`, `Rom 8`, `1 Cor 13`, `1 Cor 15`, `Heb 1`, `1 John 5`, `Sir 1`, `2 Macc 7`. (`Ps 23`, `Heb 1`, and `1 John 5` — confirming **no Comma Johanneum** — audited completely clean.)
- **Combined line-by-line coverage:** **41 chapters** audited side-by-side across Round 1 + Round 2.
- **Key bugs caught and fixed in Round 2:**
  - **Bulk-edit regressions (`R`):** Caught and fixed all singular-person demonym regressions (`1 Sam 17` Goliath's 24 `Philistines`/`Philistines's` refs, plus singular individuals across `Gen`–`Ps`), all **21** broken double-possessives (`Xites's`, `Egyptians's`, `Philistines's`), **12** singular `Menschen → humans` errors, **10** bare count-noun `human` article drops, and **20** missed minor demonyms/German nouns (incl. `John 19:29` `hyssop`, `Red Sea`, `Nazirites`). Total: **89 files / 245 replacements**.
  - **New `T1` ENHG false friend (`steupen / gesteupt`):** Pool C caught `2 Macc 7:1` `"dusted with scourges"`. A corpus-wide regex sweep uncovered **7 total** `"dust/dusted"` errors in the Apocrypha (`Wis 3:5, 16:16`, `Sir 23:10, 42:5`, `2 Macc 3:34, 3:38, 7:1`) — all fixed to `"scourged/flogged"`, plus `steupen-flog-not-dust` added to `rules.json` and `GLOSSARY.txt`.
  - **3 more scan-verified `P1` corrections:**
    - `Amos 5:26 NOTE#1` (`n983`): XML `vnd` → print **`vns`** (also fixed `output/`: `"maintain them and"` → `"maintain for us"`).
    - `Amos 5:13 NOTE#1` (`n982`): XML `that` → print **`thar`** (`output/` already read `"did not dare"`).
    - `Job 1:1 NOTE#1` (`n565`): XML `lobab` → print **`Iobab`** (`output/` already read `"Iobab"`).
  - **Pool C polish & spotted typos:** Fixed `Gen 2–3` (8 weak preterites, 7 `Mensch → human`, `3:21` `"clothed them"`), `Exod 20`, `Num 31:8` (`"they slew"`), `1 Sam 17:18, 22:9`, `Job 1:20`, `Ps 51:11`, `Eccl 3:16, 3:18`, `Isa 53:9 NOTE`, `John 1:45`, `1 Cor 13 & 15`, `Sir 1:5`, `2 Macc 7`. Total: **37 files / 69 replacements**.
  - **Test & doc sync:** Fixed `test_audit_pipeline.py` to test detectors on an isolated synthetic mini-kit rather than asserting fixed live bugs; synced `README.txt`, `GLOSSARY.txt`, `SKILL.md`, and `enhg_pitfalls.md`.

---

## 3. Final Verification Scorecard

| Metric / Check | Before Round 1 | Final Release State |
| :--- | ---: | ---: |
| `py check.py --all --quiet` | `0` failures (8 rules) | **`0` failures (11 rules)** |
| `py -m unittest discover tests` | — | **`33/33 OK`** (`0.084s`) |
| `test_audit_pipeline.py` | `3/4` (stale assertion) | **`4/4 OK`** (`0.164s`) |
| `compiled/` parity (`compile.py --all`) | `1` stale partial book | **`76/76` books exact** (`35,764` vv., `3,671` NOTEs, `2,335` XREFs, `0` placeholders, valid `.docx` XML) |
| `ENHG_FALSE_FRIEND` (core sweep) | `82` | **`13`** (all verified false positives: `10×` `fast`, `3×` Job `schlecht`) |
| `steupen / gesteupt → dust` | `7` | **`0`** (across all `25` corpus hits) |
| `VERSE_NOTE_LEXICAL_MISMATCH` | `4` | **`0`** |
| `PRINTED_NAME_DRIFT` (`Mose`) | `8` | **`0`** |
| `demonym_bad_poss` (`Xites's`) | `22` *(post-anglicization)* | **`0` errors** (only valid singular `Judg 19:1 NOTE#1` `"Levite's"`) |
| Singular-demonym regressions (`R`) | `~140` *(post-anglicization)* | **`0` errors** (all remaining 34 heuristic hits manually verified clean) |
| Singular `humans` / bare `human` (`R`) | `22` *(post-sweep)* | **`0` errors** (all remaining 6 heuristic hits verified valid) |
| `UNTRANSLATED_GERMAN_TOKEN` | `1,214` | **`0` unintended** (only intentionally retained `Egypten`, `Moren`, `Morenland`, `Jupiter`, `Cypern`, `Tattern`) |

---

## 4. Known Scope Boundaries & Invitation to Reviewers

Transparency matters when inviting scholars and readers to inspect an open translation:

1. **Line-by-line coverage:** **41 of 1,338 chapters** have been read verse-by-verse against `source/` in formal post-draft audit rounds. The remaining `1,297` chapters passed 100% of automated `check.py`, `concord.py`, false-friend, theological, structural, and regression sweeps, but may still hold subtle idioms or stylistic roughness.
2. **Remaining heuristic candidates:** Automated sweeps still surface `~487` `MIXED_ENHG_PRETERITE` heuristic candidates (many are legitimate present-tense gnomic/prophetic verses, though some narrative chapters like earlier Genesis chapters may still contain mixed past/present tense).
3. **Intentionally retained forms:**
   - `Egypten` (`228` occurrences) and `Moren` / `Morenland` (`3`) remain as Luther's printed geographic forms pending community preference.
   - `4` source-printed unmatched parentheses (`Gen 31:48`, `Isa 28:10`, `Isa 62:4`, `Ezek 21:20`) match the German source file verbatim.
   - `Nahum 2:13` (`würgets`) remains `"strangles"` as a literal lion-prey choking context.
4. **Optional scan checks still open:** `2 Macc 7:12` (`Mutter` vs. `Marter`) and `John 1:32` (`bleib` vs. `blieb`) can be spot-checked against the 1545 Wittenberg JPEGs by any reviewer.

Found something? See [`CONTRIBUTING.md`](../CONTRIBUTING.md) to report it with exact German source and (if applicable) 1545 scan evidence!
