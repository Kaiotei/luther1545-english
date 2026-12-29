# Contributing & Community Review Guide

Thank you for helping review this direct English translation of Martin Luther's 1545 (*Letzte Hand*) German Bible!

## The Golden Rule (`USER_LAW.txt`)

Every proposed change must be judged strictly against **Luther's 1545 German text** (`source/<book>/chNNN.txt` and, when the XML looks corrupt, the Hans Lufft 1545 Wittenberg print scan).

- **Do NOT** propose edits simply to make a verse sound like KJV, NKJV, NIV, ESV, or any other English Bible.
- Awkward literal English that accurately renders Luther's German is preferred over a smooth English paraphrase.
- Always check [`USER_LAW.txt`](USER_LAW.txt), [`GLOSSARY.txt`](GLOSSARY.txt), and [`rules.json`](rules.json) before editing.

---

## No GitHub Account? Contribute by Email

Many pastors, historians, German readers, and proofreaders do not use GitHub pull requests — you can send review notes directly to:

- **Email:** **`kyle@1333covenant.com`**
- **Subject:** `Luther 1545 Review — [Book Chapter]`

Just paste this 3-line template (even one verse at a time helps):

```text
Reference: Romans 3:28 (or Genesis 1:2 NOTE#1)
Issue / Proposed Fix: [describe the issue and suggested English]
Source / Scan Note (optional): [1545 German wording or Archive.org n{N} page]
```

See the standalone [`docs/REVIEWER_PACKET.md`](docs/REVIEWER_PACKET.md) (or attachable PDF [`compiled/Luther_1545_Reviewer_Packet.pdf`](compiled/Luther_1545_Reviewer_Packet.pdf)) for a 1-page overview and four side-by-side sample chapters.

---

## How to Report an Issue (GitHub)

Open a GitHub Issue with:
1. **Reference:** Book, chapter, verse (or `NOTE#N`).
2. **Category:**
   - `P1` — XML/OCR corruption in `source/` (include Archive.org `bibliagermanica10000vari` page image number `n{N}`)
   - `P2` — Missing or misplaced margin `NOTE` or `XREF` (include scan page `n{N}`)
   - `T1` — Critical meaning / lexical / theological error (e.g., ENHG false friend, dropped clause)
   - `T2` — Moderate grammatical, nuance, or verse-vs-NOTE alignment error
   - `T3` — ENHG apocopated weak preterite / mixed narrative tense
   - `T4` — Minor consistency, punctuation, or convention drift
3. **Current German (`source/`)**, **Current English (`output/`)**, and your **Proposed English** with a brief explanation.

### Checking the 1545 Wittenberg Print Scans
- Primary facsimile: `https://archive.org/details/bibliagermanica10000vari`  
  Direct page image: `https://archive.org/download/bibliagermanica10000vari/page/n{N}_w1800.jpg`
- Cross-check copy: `https://archive.org/details/1545-biblia-wittenberg`

*(Note: Never confirm a `P1`/`P2` claim from Archive.org OCR alone — inspect the JPEG image directly.)*

---

## Submitting a Pull Request

1. Edit the chapter file under `output/<book>/chNNN.txt` (not `compiled/`).
2. If fixing a visually verified XML error, add the entry with page-image evidence to `source/_original/print_corrections.json` and run:
   ```powershell
   py prepare_source.py
   ```
3. Run the automated gates and unit tests:
   ```powershell
   py check.py --all --quiet
   py -m unittest discover tests
   py -m unittest discover .agents\skills\luther1545-accuracy-audit\scripts
   ```
4. Rebuild compiled editions so `compiled/` stays in sync:
   ```powershell
   py compile.py --all
   ```

For deeper chunked audits, see the included read-only skill at [`.agents/skills/luther1545-accuracy-audit/SKILL.md`](.agents/skills/luther1545-accuracy-audit/SKILL.md).
