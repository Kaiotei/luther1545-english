# 1545 Early New High German (ENHG) & Kit-Specific Audit Pitfalls

Reference guide for auditing Luther's 1545 *Biblia Deudsch* (Letzte Hand) under `USER_LAW.txt`.

---

## 1. ENHG False Friends (High-Frequency `T1` Traps)

Words whose 1545 meaning differs sharply from modern German or cognates:

| 1545 German | Mistaken Rendering | Accurate 1545 Meaning | Notes / Examples |
| :--- | :--- | :--- | :--- |
| `erwürgen` | strangle / choke | **slay / kill / put to death** | General lethal violence; e.g., Gen 34:25 explicitly says *"erwürgeten ... mit der scherffe des schwerts"* (with the sharpness of the sword). |
| `steupen` / `gesteupt` | dust / dusted | **flog / scourge / beat** | ENHG *stäupen* (flog/scourge), distinct from *stäuben*/*Staub* (dust); e.g., 2 Macc 7:1 *"mit Geisseln vnd Riemen gesteupt"*. |
| `Geschichte` / `Geschichten` | story / stories | **events / happenings / things done** | e.g., Gen 22:1 *"Nach diesen Geschichten"* = "After these events/things" (not fictional "stories"). |
| `anbeten` / `angebetet` | pray | **worship / bow down in worship** | Distinct from `beten` (pray); e.g., Gen 22:5 *"wenn wir angebetet haben"*. |
| `fast` | almost / nearly | **very / greatly / exceedingly** | Standard 16th-century intensifier (`fast seer`, `fast gros`). |
| `schlecht` | bad / evil / wicked | **plain / simple / straight / upright** | e.g., `schlecht vnd recht`. |
| `Freund` / `Freundschafft` | friend / friendship | **kinsman / kindred / kinship** | Often family/blood relation (`deine Freundschafft`). |
| `elend` | miserable (only) | **exile / foreign land / wretched** | Check context (`im Elend` = in exile/foreign land). |
| `from` / `fromm` | (check consistency) | **pious / upright / godly** | Check `logs/` for book-level choice (`pious` in Genesis). |
| `on` | on | **without / except** | Modern *ohne* (e.g., Gen 39:9 `"On dich"` = except you). |
| `fur` / `für` | for (only) | **before** (spatial/rank) or **for** | e.g., `"fur Gott"` = before God; `"fur dem HERRN"` = before the LORD. |
| `ander` | other (when ordinal) | **second** (in sequence) or **other** | e.g., `der ander Tag` = the second day. |
| `rechen` | reckon (in punishment) | **avenge** | Distinct from `rechnen` (reckon/count). |
| `tichten` | write poetry | **devise / imagine / frame** | e.g., Gen 8:21 `"tichten des menschlichen hertzen"`. |
| `Schnur` | string (only) | **daughter-in-law** or **cord/line** | Context-dependent (Gen 11:31 vs Josh 14). |
| `Schwiger` | silent | **mother-in-law** | Standard ENHG kinship term. |

---

## 2. ENHG Apocopated Weak Preterites (`T3`)

In 1545 Early New High German, weak verbs routinely drop the final `-e` of the past tense (`-ete` -> `-et`), making the **3rd-person singular preterite look identical to the present tense**:
- `machet` (= *machete*, made) vs present *macht*/*machet*
- `scheidet` (= *scheidete*, separated)
- `nennet` (= *nennete*, named)
- `schwebet` (= *schwebete*, hovered)
- `setzet` / `setzt` (= *setzete*, set)
- `heiliget` (= *heiligete*, sanctified)
- `pflantzet` (= *pflanzete*, planted)
- `bawet` (= *bauete*, built)
- `saget` (= *sagete*, told/said)
- `recket` (= *reckete*, stretched)
- `fasset` (= *fassete*, grasped)
- `opffert` (= *opferte*, offered)
- `keret` (= *kehrete*, turned)
- `wonet` (= *wohnete*, dwelt/lived)
- `zeuget` (= *zeugete*, begot)
- `segnet` (= *segnete*, blessed)

**Audit check**: `logs/chunk-001-resources.txt` (line 76) records that Genesis 1–3 initially kept some of these in the present tense, yet neighboring verses or even clauses **inside the same verse** shift to past tense (e.g., Gen 22:9 `"Abraham builds an altar there, and laid the wood on it, and bound his son Jsaac, laid him on the altar"`). Always flag mixed narrative tense under `T3`.

---

## 3. Zefania XML (`LUT.1545.LH.xml`) Transcription & OCR Suspects (`P1` / `P2`)

The electronic XML contains residual OCR/transcription errors that must be checked directly against the Archive.org 1545 Wittenberg JPEG scans (`bibliagermanica10000vari`, cross-checked with `1545-biblia-wittenberg`):
- **Common Fraktur/Antiqua confusions**:
  - `f` vs `ſ` (long s)
  - `u` vs `n` (e.g., `vng` for `vnd` in Rom 3:26)
  - `r` vs `t` vs `i` (`dei` for `der` or `die` in Gen 24:27, 37:2)
  - `l` vs `i` in Antiqua Latin notes (e.g., Gen 22:14 NOTE `"sit plus valde"` -> inspect scan for `"sit pius valde"`!)
  - `b` / `l` / `e` slips (e.g., Gen 25:28 `"blieb hatte"` -> scan check for `"lieb hatte"`)
  - `fertigkeit` vs `fettigkeit` (`r` vs `t` in Gen 27:28)
  - `schaffen` vs `schlaffen` (Gen 28:11 — check 1545 print to verify whether `schaffen` is an XML typo or genuine 1545 print form)
  - `thet mir jr` (Gen 21:1 — check scan for `mit jr`)
  - Digits glued to words or decorated initials misread as digits (`1Aran`, `3ott`, `23Vnd`)
  - Dropped opening word on margin notes (seen in Gen 49:20, 49:21, 49:27)

**Rule**: Never assume a weird form is an XML error or a genuine 1545 print quirk without **visually reading the JPEG scan**.

---

## 4. Verse-vs-NOTE Caption Lexical Mismatches (`T2`)

On 2026-11-30, missing 1545 margin captions were restored as `NOTE:` lines via `print_corrections.json` and translated independently of the earlier verse text. This created internal lexical contradictions between a verse and its own margin caption:
- **Gen 1:11**: German verse `Gras vnd Kraut ... vnd fruchtbare Bewme` -> `"grass and plants ... and fruitful trees"`, while `NOTE: Gras. Kraut. Bewme.` -> `"Grass. Herb. Trees."` (`Kraut` translated inconsistently across adjacent lines).
- **Gen 1:24**: German verse `Vieh / Gewürm vnd Thier auff Erden` -> `"livestock, vermin, and animals upon the earth"`, while `NOTE: Vieh. Gewürm. Thier auff Erden.` -> `"Cattle. Creeping things. Beasts on earth."`

Always compare every `NOTE:` caption directly against its parent verse for terminology alignment.

---

## 5. Untranslated German Tokens vs. Kept Printed Names

- **Personal names**: Per `USER_LAW.txt` and `MASTER_INSTRUCTION.txt`, personal names stay as Luther printed them (`Jsaac`, `Heua`, `Dauid`, `Mose`, `Vz`, `Rebeca`, `BerSaba` / `BerSeba`). Flag **deviations** from the printed spelling (e.g., `"Moses"` in Gen 50:26 where source has `Mose`) as `T4`.
- **Place names & demonyms**: `MASTER_INSTRUCTION.txt` allows ordinary English forms for place names, while logs track book choices. However, **untranslated German common nouns or demonyms** left verbatim in English (e.g., an untranslated `"the Syrer"` instead of `"the Syrian"` / `"the Syrians"`) are `T2` errors.

---

## 6. Compiled Staleness Check

`compiled/books/` may lag behind recent edits to `output/` until `py compile.py --all` is re-run. **Always audit `output/<book>/chNNN.txt`**, and report `compiled/` staleness in the report header without touching any files.
