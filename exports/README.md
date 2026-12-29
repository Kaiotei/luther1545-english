# Open Bible-Software Data Formats

Generated directly from the audited `source/` (1545 German) and `output/` (English) files using `py build_exports.py` (Python standard library only).

| Format | Path | Scope | Notes |
| :--- | :--- | :--- | :--- |
| **JSON (`scrollmapper` schema)** | `json/Luther1545_English_scrollmapper.json` | 66-book canon | Exact `scrollmapper/bible_databases` structure for direct PR submission |
| **JSON (Full Bilingual)** | `json/Luther1545_English_full.json` | 76 books + Apocrypha | Paired English & 1545 German, 3,671 bilingual `NOTE`s, 2,335 `XREF`s |
| **CSV (`scrollmapper` schema)** | `csv/Luther1545_English_scrollmapper.csv` | 66-book canon | `Book,Chapter,Verse,Text` |
| **CSV (Full Bilingual Verses)** | `csv/Luther1545_English_verses.csv` | 76 books + Apocrypha | English, 1545 German, notes, and xrefs |
| **CSV (Luther Notes Only)** | `csv/Luther1545_English_notes.csv` | 3,671 notes | Paired English & 1545 German marginal notes |
| **SQLite + FTS5** | `sqlite/Luther1545_English.sqlite` | 76 books + Apocrypha | Indexed relational DB with external-content FTS5 search (`verses_fts`) |
| **OSIS 2.1.1 XML** | `osis/Luther1545_English.osis.xml` | 76 books + Apocrypha | Milestoned `<chapter>` & `<verse>`, `<note type="study">` & `crossReference` |
| **USFM 3.0** | `usfm/01_GEN.usfm` .. `76_MAN.usfm` | 76 books + Apocrypha | Standard Paratext / USFM markers with inline `\f` and `\x` |
| **CrossWire SWORD** | `sword/` | 76 books + Apocrypha | `mods.d/luther1545en.conf` + reproducible `build_sword_module.sh` (`osis2mod`) |

## SQLite Quick Queries

```sql
-- Look up Romans 3:28
SELECT b.english, v.chapter, v.verse, v.english_text, v.german_text
FROM verses v JOIN books b ON b.id = v.book_id
WHERE b.english = 'Romans' AND v.chapter = 3 AND v.verse = 28;

-- Full-text search across English and 1545 German using FTS5
SELECT b.english, v.chapter, v.verse, v.english_text
FROM verses_fts f
JOIN verses v ON v.id = f.rowid
JOIN books b ON b.id = v.book_id
WHERE verses_fts MATCH '"through faith alone"'
LIMIT 20;
```

## Submitting to `scrollmapper/bible_databases`

Use `json/Luther1545_English_scrollmapper.json` and `csv/Luther1545_English_scrollmapper.csv` — both match the upstream 66-book schema (`translation`/`books`/`chapters`/`verses` and `Book,Chapter,Verse,Text`).

## Building the CrossWire SWORD Module (Xiphos, AndBible, PocketSword, BibleTime)

With CrossWire SWORD tools (`osis2mod`) installed:

```bash
cd exports/sword
bash build_sword_module.sh
```

This outputs `Luther1545En.zip` using `Versification=Luther` (`-v Luther -z z -b 4 -N`), which preserves both Luther's marginal study notes (`OSISFootnotes`) and cross-references (`OSISScripref`).

## License

- **English translation & export files:** MIT License — Copyright (c) 2026 Kaiotei ([1333 Covenant](https://1333covenant.com)).
- **1545 German source (`LUT.1545.LH`):** Public Domain.
