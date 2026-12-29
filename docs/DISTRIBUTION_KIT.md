# Distribution & Submission Kit — Luther 1545 (*Letzte Hand*) English

Copy-paste-ready submission packages for external repositories, archives, e-book stores, and print-on-demand platforms.

**Canonical Links**
- **GitHub Repository:** `https://github.com/Kaiotei/luther1545-english`
- **GitHub Release `v1.0.0` (direct downloads):** `https://github.com/Kaiotei/luther1545-english/releases/tag/v1.0.0`
- **Live Bilingual Web Reader:** `https://1333covenant.com/bible/luther1545/`
- **Publisher / Credit:** 1333 Covenant (`https://1333covenant.com`)
- **License:** MIT License (`https://opensource.org/licenses/MIT`) · 1545 German source (`LUT.1545.LH`): Public Domain

---

## 1. Archive.org (Internet Archive)

Preserve this translation permanently alongside the 1545 Wittenberg Hans Lufft scan (`bibliagermanica10000vari`) used for verification.

1. Go to `https://archive.org/upload` (sign in / create free account).
2. Upload from the `v1.0.0` GitHub Release (or local `compiled/` & `exports/`):
   - `Luther_1545_English.pdf` (1,909 pp., 6×9 Study Bible)
   - `Luther_1545_Notes_Only.pdf` (197 pp., 3,671 Luther margin notes)
   - `Luther_1545_English.epub` (EPUB 3 e-reader edition)
   - `Luther1545_English.sqlite` (SQLite + FTS5 database)
   - `Luther1545_English.osis.xml` (OSIS 2.1.1 XML)
3. **Metadata:**
   - **Title:** `Martin Luther's 1545 Bible (Letzte Hand) — Direct Modern-English Translation`
   - **Creator:** `Martin Luther; translated by Kaiotei / 1333 Covenant`
   - **Date:** `2026`
   - **Language:** `English` (with parallel source references to Early New High German, 1545)
   - **Subject tags:** `Martin Luther`, `Luther Bible 1545`, `Letzte Hand`, `Biblia Deudsch`, `English Bible translation`, `Early New High German`, `Reformation`, `Apocrypha`, `1333 Covenant`, `open source`
   - **License:** `MIT License (English translation & tooling); Public Domain source (LUT.1545.LH)`
   - **Description:**
     > A complete, direct modern-English translation of Martin Luther's 1545 German Bible (*Biblia Deudsch / Letzte Hand*) — all 76 books (39 Old Testament, 27 New Testament, 10 Apocrypha), 1,338 chapters, 35,764 verses, 3,671 translated Luther marginal study notes, and 2,335 cross-references. Built with automated structural/glossary guardrails and visually verified against Archive.org's 1545 Wittenberg print scan (`https://archive.org/details/bibliagermanica10000vari`).
     >
     > Live side-by-side bilingual reader: https://1333covenant.com/bible/luther1545/
     > Source & audit logs: https://github.com/Kaiotei/luther1545-english
     >
     > Disclaimer: This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future. Soli Deo gloria.

---

## 2. `scrollmapper/bible_databases` (GitHub Pull Request)

Both files match the exact upstream 66-book Protestant canon schema:
- `exports/json/Luther1545_English_scrollmapper.json` (`6.33 MB`, `66` books, `31,174` verses)
- `exports/csv/Luther1545_English_scrollmapper.csv` (`4.22 MB`, `Book,Chapter,Verse,Text`)

### Commands
```bash
gh repo fork scrollmapper/bible_databases --clone
cd bible_databases
git checkout -b add-luther-1545-english
# Copy the two files into the repo's matching format directories (check upstream folder layout first)
#   formats/json/Luther1545En.json
#   formats/csv/Luther1545En.csv
git add .
git commit -m "Add Luther 1545 (Letzte Hand) English translation (MIT)"
git push origin add-luther-1545-english
```

### PR Title
`Add Martin Luther 1545 (Letzte Hand) Direct English Translation (MIT)`

### PR Body
```markdown
This PR adds a direct modern-English translation of **Martin Luther's 1545 German Bible** (*Biblia Deudsch / Letzte Hand*), covering the 66-book Protestant canon (`31,174` verses) in the standard `scrollmapper` JSON and CSV schemas.

- **Source Repo:** https://github.com/Kaiotei/luther1545-english (also includes the 10 Apocrypha books, 3,671 translated Luther marginal notes, 1545 German parallel text, OSIS, USFM, SQLite+FTS5, and SWORD packaging)
- **Live Bilingual Reader:** https://1333covenant.com/bible/luther1545/
- **License:** MIT License (Copyright (c) 2026 Kaiotei); 1545 German source (`LUT.1545.LH`) is Public Domain.
- **QA:** Automated structural/glossary checks (`0` failures), `33/33` unit tests, `4/4` audit-pipeline tests, and visual spot-verification against Archive.org 1545 Wittenberg print scans.

*Disclaimer: This is an ongoing project inviting independent audits from English and German speakers, leaders, and organizations. Soli Deo gloria.*
```

---

## 3. Zenodo (Citable DOI for Academic Use)

1. Sign in at `https://zenodo.org` using your GitHub account.
2. Go to **GitHub** settings inside Zenodo and toggle **ON** `Kaiotei/luther1545-english`.
3. Every future GitHub Release (or manually archiving `v1.0.0`) automatically receives a permanent **DOI** you can cite in papers, seminaries, and the `README.md` badge.

---

## 4. Hugging Face Datasets (EN ↔ 1545 DE Parallel Corpus)

Create a new public dataset repo (e.g. `Kaiotei/luther1545-parallel-en-de`), upload:
- `exports/csv/Luther1545_English_verses.csv` (`35,764` aligned verse rows)
- `exports/csv/Luther1545_English_notes.csv` (`3,671` aligned Luther margin note rows)

Paste this YAML + card as the dataset `README.md`:

```yaml
---
license: mit
language:
  - en
  - de
task_categories:
  - translation
pretty_name: Luther 1545 (Letzte Hand) Parallel Early New High German - English Bible
tags:
  - bible
  - early-new-high-german
  - historical-translation
  - martin-luther
  - parallel-corpus
---

# Luther 1545 (*Letzte Hand*) Parallel EN ↔ 1545 DE Corpus

35,764 verse-aligned rows and 3,671 aligned Luther marginal study notes pairing **Early New High German** (1545 *Biblia Deudsch / Letzte Hand*, Public Domain) with a direct modern-English translation (MIT, [1333 Covenant](https://1333covenant.com)).

- **Live Reader:** https://1333covenant.com/bible/luther1545/
- **Source & Audit Reports:** https://github.com/Kaiotei/luther1545-english
- **Disclaimer:** Ongoing project inviting independent audits by English and German speakers. *Soli Deo gloria.*
```

---

## 5. CrossWire SWORD, eBible.org, HelloAO, E-Book Stores & Print-on-Demand

| Platform | Asset to Submit | Direct URL / Note |
| :--- | :--- | :--- |
| **CrossWire SWORD / AndBible / Xiphos / BibleTime** | `Luther1545En.zip` (auto-built by `.github/workflows/build-sword.yml`) | Attached to [Release `v1.0.0`](https://github.com/Kaiotei/luther1545-english/releases/tag/v1.0.0); `Versification=Luther` |
| **eBible.org / HelloAO Free Use Bible API** | `exports/usfm/*.usfm` (76 files) or `exports/osis/Luther1545_English.osis.xml` | MIT-licensed, open for API ingestion |
| **Kobo / Apple Books / Draft2Digital / Gumroad / Ko-fi** | `Luther_1545_English.epub` (`2.03 MB`) | List as **\$0 Free**; credit `1333 Covenant` |
| **Lulu / Amazon KDP (Paperback)** | `Luther_1545_Notes_Only.pdf` (`197 pp.`, 6×9 trade trim) | Already paperback-sized; full Bible (`1,909 pp.`) can be split into 2–3 volumes to fit KDP's ~828-page limit |

### Short Submission Blurb (for forums, API maintainers, and directories)
> **Luther 1545 (*Letzte Hand*) — Direct Modern-English Translation (MIT, 1333 Covenant):** Complete 76-book translation (39 OT, 27 NT, 10 Apocrypha; 35,764 verses; 3,671 translated Luther marginal study notes; 2,335 cross-references) translated directly from Luther's printed 1545 Early New High German without conforming to existing English Bibles. Includes a live side-by-side bilingual reader with Archive.org 1545 scan links (`https://1333covenant.com/bible/luther1545/`), EPUB 3, 6×9 PDFs, SQLite+FTS5, JSON/CSV, OSIS 2.1.1, USFM 3.0, and an auto-built CrossWire SWORD module (`https://github.com/Kaiotei/luther1545-english/releases/tag/v1.0.0`). Ongoing project inviting independent audits — *Soli Deo gloria*.
