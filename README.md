# Luther 1545 (*Letzte Hand*) — Direct English Translation Kit

A **complete 76-book first draft** — open for scholarly and community review — translated directly into modern English from **Martin Luther's 1545 German Bible** (*Biblia Deudsch / Letzte Hand*), including Luther's marginal study notes and cross-references. Every chapter passes automated structural and glossary checks (`0` failures across `1,338` chapters), and `41` chapters have been audited line-by-line against the German source and 1545 Wittenberg print scans.

> **Core Rule (`USER_LAW.txt`):** Truth outranks readability. No English Bible is a source, a check, a model, or a target. Luther's printed 1545 German decides each line.

> **Project Credit & Contact:** Initiated and published by **Kyle Steinkopf (Kaiotei)** with **[1333 Covenant](https://1333covenant.com)** · **`kyle@1333covenant.com`**

> **Disclaimer:** This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future. *Soli Deo gloria.* *(See [`DISCLAIMER.md`](DISCLAIMER.md), [`docs/REVIEWER_PACKET.md`](docs/REVIEWER_PACKET.md), and [`CONTRIBUTING.md`](CONTRIBUTING.md).)*

---

## Corpus at a Glance

| Metric | Count |
| :--- | ---: |
| **Total Books** | **76** (39 OT + 27 NT + 10 Apocrypha) |
| **Chapters** | **1,338** (`1,189` canon + `149` Apocrypha) |
| **Verses** | **35,764** (`31,174` canon + `4,590` Apocrypha) |
| **Translated Luther `NOTE`s** | **3,671** |
| **Preserved `XREF` Lines** | **2,335** |
| **Automated Gate (`check.py --all`)** | **0 failures** |
| **Test Suites** | **`33/33` kit tests + `4/4` audit-pipeline tests passing** |

---

## Read & Download

Ready-to-read compiled editions (all 76 books, rebuilt after the final pre-publication audit):

- **EPUB 3 E-Reader Edition (`.epub`, 2.03 MB, reflowable, hyperlinked pop-up footnotes):** [`compiled/Luther_1545_English.epub`](compiled/Luther_1545_English.epub) *(Kindle / Kobo / Apple Books / Calibre)*
- **Whole Bible (`.pdf`, 1,909 pp., 6×9 trade layout, bookmarked):** [`compiled/Luther_1545_English.pdf`](compiled/Luther_1545_English.pdf)
- **Luther’s 3,671 Study Notes Companion (`.pdf`, 197 pp., bookmarked):** [`compiled/Luther_1545_Notes_Only.pdf`](compiled/Luther_1545_Notes_Only.pdf)
- **Whole Bible (`.txt`):** [`compiled/Luther_1545_English.txt`](compiled/Luther_1545_English.txt)
- **Whole Bible (`.md`):** [`compiled/Luther_1545_English.md`](compiled/Luther_1545_English.md)
- **Whole Bible (`.docx`):** [`compiled/Luther_1545_English.docx`](compiled/Luther_1545_English.docx)
- **Individual Books (`.txt`, `.md`, `.docx`):** [`compiled/books/`](compiled/books/)

Canonical and Apocryphal chapter-by-chapter files live in [`output/`](output/), paired 1-to-1 with the plain-text 1545 German source in [`source/`](source/).

### Interactive Bilingual Web Reader (`1333covenant.com`)

A self-contained static HTML/CSS/JS side-by-side reader in [`web_reader/`](web_reader/) — zero build step, zero external CDN dependencies:

- Side-by-side **1545 German (`source/`) + Modern English (`output/`)** with Bilingual / English / German modes and Light / Sepia / Dark themes
- Instant reference lookup (`Rom 3:28`, `Gen 1:2`, `Ps 23`, `1Mo 1:1`, etc.) and lazy-cached full-text search across English, 1545 German, and Luther’s notes
- Hoverable & clickable **Luther marginal notes** (both English and 1545 German) and cross-references (`XREF`)
- Direct links to each chapter and verse’s **Hans Lufft 1545 Wittenberg Archive.org scan** (`bibliagermanica10000vari`), badged *Verified* (`526` scan-anchored chapters) or *Estimated*

Preview locally: `py -m http.server 8000 -d web_reader` (see [`web_reader/README.md`](web_reader/README.md) for deployment).

### Open Bible-Software Data Formats

Ready-to-use structured exports in [`exports/`](exports/) (see [`exports/README.md`](exports/README.md)):

- **JSON (`scrollmapper/bible_databases` schema, 66 books):** [`exports/json/Luther1545_English_scrollmapper.json`](exports/json/Luther1545_English_scrollmapper.json)
- **JSON (Full 76-book bilingual + notes & xrefs):** [`exports/json/Luther1545_English_full.json`](exports/json/Luther1545_English_full.json)
- **CSV (66-book `scrollmapper`, 76-book bilingual verses, 3,671 Luther notes):** [`exports/csv/`](exports/csv/)
- **SQLite + FTS5 full-text search (17.58 MB):** [`exports/sqlite/Luther1545_English.sqlite`](exports/sqlite/Luther1545_English.sqlite)
- **OSIS 2.1.1 XML (76 books, milestoned):** [`exports/osis/Luther1545_English.osis.xml`](exports/osis/Luther1545_English.osis.xml)
- **USFM 3.0 (76 per-book `.usfm` files):** [`exports/usfm/`](exports/usfm/)
- **CrossWire SWORD Module Packaging (`osis2mod`):** [`exports/sword/`](exports/sword/) *(Xiphos, AndBible, PocketSword, BibleTime)*

---

## Distinctive Features

- **Direct from Luther's 1545 *Letzte Hand* Early New High German** — not the later modernized *Bolsinger* / *Canstein* spelling tradition.
- **No Comma Johanneum** at `1 John 5:7–8`, faithful to Luther's 1545 text.
- **Key Lutheran wording preserved:** `allein / alleine` → `"alone"` (`Romans 3:28`: *"alone through faith"*), `gerecht werden` → `"become righteous"`, `rechtfertigen` → `"justify"`, `Busse` → `"repentance"` (never *"penance"*), `Gnade` → `"grace"`, `Gemeine` → `"congregation"` (never *"church"* unless German has `Kirche`), `Heiland` → `"Savior"`.
- **Divine-name distinction preserved:** `HERR / HERRN / HERRE` → **`LORD`**, while `HErr / Herr` → **`Lord`** / **`lord`**.
- **Printed personal names retained:** `Jhesus`, `Dauid`, `Jsaias`, `Elias`, `Mose` (where print has `Mose`), etc.
- **1545 Print Outranks Electronic XML:** Verified discrepancies in the digital Zefania XML are logged with Archive.org Wittenberg page citations in [`source/_original/print_corrections.json`](source/_original/print_corrections.json).

---

## Documentation & Quality Reports

| Document | Contents |
| :--- | :--- |
| [`docs/REVIEWER_PACKET.md`](docs/REVIEWER_PACKET.md) | **Reviewer Packet:** 1-page summary, review priorities, email template, and 4 full side-by-side sample chapters (Genesis 1, Psalm 23, Isaiah 53, Romans 3); PDF at [`compiled/Luther_1545_Reviewer_Packet.pdf`](compiled/Luther_1545_Reviewer_Packet.pdf) |
| [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) | Translation process, source/print authority, AI models & tools used, custom `luther1545-accuracy-audit` skill, and automated guardrails |
| [`docs/AUDIT_AND_ACCURACY.md`](docs/AUDIT_AND_ACCURACY.md) | Multi-pass audit architecture, 1545 scan verification log, before→after QA scorecard, and honest review scope |
| [`docs/COMPARISON_REPORT.md`](docs/COMPARISON_REPORT.md) | Post-hoc textual similarity benchmark vs. KJV & BBE (plus instructions to run locally against NKJV & NIV) |
| [`docs/LUTHER_1545_VS_KJV.md`](docs/LUTHER_1545_VS_KJV.md) | Summary & visual infographic of the 8 fundamental differences vs. KJV |
| [`docs/DISTRIBUTION_KIT.md`](docs/DISTRIBUTION_KIT.md) | Ready-to-submit packages for Archive.org, `scrollmapper`, Zenodo, Hugging Face, SWORD, e-book stores, and print-on-demand |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to spot-check chapters, verify 1545 scans, and submit issues or pull requests |
| [`DISCLAIMER.md`](DISCLAIMER.md) | Project status & open invitation for independent audits |
| [`USER_LAW.txt`](USER_LAW.txt) | The governing authority hierarchy for the translation |
| [`SOURCE_AND_LICENSE.txt`](SOURCE_AND_LICENSE.txt) | Full attribution for the Public Domain 1545 German XML source |
| [`README.txt`](README.txt) | Original kit quick-reference guide |

---

## Quick Start (Python 3.9+, Standard Library Only)

```powershell
# Verify all 1,338 chapters against structural & glossary rules
py check.py --all --quiet

# Run kit and audit-pipeline test suites
py -m unittest discover tests
py -m unittest discover .agents\skills\luther1545-accuracy-audit\scripts

# Look up how any German term is translated across the corpus
py concord.py rechtfertig
py concord.py --english worship

# Rebuild compiled/ (.txt, .md, .docx)
py compile.py --all

# Rebuild EPUB 3 edition (standard library only)
py build_epub.py

# Rebuild open Bible-software exports (JSON, CSV, SQLite+FTS5, OSIS, USFM, SWORD)
py build_exports.py

# Rebuild interactive bilingual web reader (web_reader/)
py build_web_reader.py

# Rebuild reader PDFs (requires reportlab; core kit remains stdlib-only)
py build_pdfs.py

# Compare canon post-hoc against an external translation JSON or TXT
py compare_translations.py --json path\to\KJV.json --name KJV
```

---

## Luther 1545 vs. King James Version

![Luther 1545 vs. King James Version Infographic](docs/luther_1545_vs_kjv.png)

See [`docs/LUTHER_1545_VS_KJV.md`](docs/LUTHER_1545_VS_KJV.md) for the full 8-point summary.

---

## About the Translator & Contact

This project was conceived, built, and released as an open scholarly resource by **Kyle Steinkopf (Kaiotei)** through **[1333 Covenant](https://1333covenant.com)**. It is offered freely under the MIT License so pastors, Germanists, seminaries, and readers can read, test, fork, and improve it without friction.

- **Email (feedback, scholarly review, partnerships, no GitHub required):** **`kyle@1333covenant.com`**
- **GitHub Issues:** [Open an issue](https://github.com/Kaiotei/luther1545-english/issues)
- **Reviewer Packet (start here):** [`docs/REVIEWER_PACKET.md`](docs/REVIEWER_PACKET.md) · [`compiled/Luther_1545_Reviewer_Packet.pdf`](compiled/Luther_1545_Reviewer_Packet.pdf)
- **Citation:** [`CITATION.cff`](CITATION.cff) (tagged snapshot [`v1.0.0`](https://github.com/Kaiotei/luther1545-english/releases/tag/v1.0.0))

---

## License & Credits

- **Project:** **[1333 Covenant](https://1333covenant.com)** · Kyle Steinkopf (Kaiotei) · `kyle@1333covenant.com`
- **English Translation, Scripts, Audit Tooling & Docs:** [MIT License](LICENSE) — Copyright (c) 2026 Kyle Steinkopf (Kaiotei) / 1333 Covenant.
- **1545 German Source Text (`source/`):** Public Domain — Zefania XML `LUT.1545.LH` / CrossWire `GerLut1545lh` (see [`SOURCE_AND_LICENSE.txt`](SOURCE_AND_LICENSE.txt)).
