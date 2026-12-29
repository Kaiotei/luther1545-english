# Post-Hoc Translation Similarity Benchmark (KJV, BBE, NKJV, NIV)

> **Independence Notice (`USER_LAW.txt`):** No English Bible was consulted, checked, modeled, or targeted while drafting or auditing the Luther 1545 English translation. This report is strictly **post-hoc and analytical**, measuring how closely our independent translation aligns lexically and sequentially with major English Bibles — and demonstrating why differences occur.

All metrics were produced by [`compare_translations.py`](../compare_translations.py) (standard library only) across the **66 Protestant canonical books** (Luther 1545's 10 Apocrypha books are excluded here because standard KJV/BBE JSON corpora contain only the 66-book canon).

---

## 1. Headline Similarity Results (66 Canonical Books)

| Translation Pair | Aligned Verses | Coverage | Exact Normalized Match | Token Jaccard Overlap | Word-Order Sequence | Character Sequence | **Composite Similarity** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Luther 1545 English vs. KJV** | 30,969 | 99.34% | **0.10%** | 40.39% | 50.92% | 66.73% | **45.65%** |
| **Luther 1545 English vs. BBE** | 30,953 | 99.29% | **0.07%** | 34.47% | 44.08% | 59.17% | **39.28%** |
| **KJV vs. BBE *(baseline)*** | 31,086 | 99.95% | **0.98%** | 41.42% | 52.84% | 65.81% | **47.13%** |

### How to Read These Numbers
- **Exact Normalized Match** — `%` of verses that are word-for-word identical after lowercasing and stripping punctuation. Only **0.10%** of Luther 1545 English verses match KJV verbatim (and **0.07%** match BBE) — roughly **10× fewer** verbatim matches than KJV vs. BBE (`0.98%`).
- **Token Jaccard Overlap** — average per-verse unique-word overlap `|A ∩ B| / |A ∪ B|`.
- **Word-Order Sequence** — average per-verse `difflib.SequenceMatcher` ratio over ordered word tokens (rewards shared phrasing and sequence).
- **Character Sequence** — average per-verse `difflib.SequenceMatcher` ratio over normalized character strings.
- **Composite Similarity** — unweighted mean of **Token Jaccard** + **Word-Order Sequence** (`45.65%` Luther–KJV vs. `47.13%` KJV–BBE baseline).

**Takeaway:** Our translation shares the **same biblical content** as KJV and BBE — landing right inside the natural inter-translation band (`45.65%` vs. `47.13%` baseline) — while remaining **lexically and syntactically independent** (`0.10%` verbatim match).

*(Alignment note: Luther 1545 uses traditional German/Luther versification in parts of Psalms, Minor Prophets, and a few other chapters, so `205` Luther verses and `133` KJV verses do not share an identical `(book, chapter, verse)` coordinate.)*

---

## 2. Breakdown by Canonical Section (Composite Similarity %)

| Section | Luther vs. KJV | Luther vs. BBE | KJV vs. BBE *(baseline)* | Notes |
| :--- | ---: | ---: | ---: | :--- |
| **Pentateuch** (Gen–Deut) | 46.09% *(n=5,821)* | 40.39% *(n=5,821)* | 47.16% *(n=5,852)* | Narrative prose tracks closely |
| **History** (Josh–Esth) | 49.08% *(n=6,977)* | 42.76% *(n=6,977)* | 54.57% *(n=7,018)* | Highest OT overlap (lists/genealogies) |
| **Wisdom & Poetry** (Job–Song) | 34.91% *(n=4,775)* | 29.84% *(n=4,775)* | 41.08% *(n=4,785)* | Luther's vivid German idioms diverge sharply |
| **Major Prophets** (Isa–Dan) | 43.56% *(n=4,429)* | 37.66% *(n=4,429)* | 44.56% *(n=4,440)* | Within 1 pt of KJV–BBE baseline |
| **Minor Prophets** (Hos–Mal) | 39.20% *(n=1,012)* | 35.10% *(n=1,012)* | 45.13% *(n=1,050)* | Distinct versification + terse poetry |
| **Gospels & Acts** (Matt–Acts) | **51.49%** *(n=4,785)* | **44.44%** *(n=4,770)* | 47.13% *(n=4,771)* | **Closer to KJV than KJV is to BBE** |
| **Epistles & Revelation** (Rom–Rev) | **49.67%** *(n=3,170)* | 39.63% *(n=3,169)* | 44.00% *(n=3,170)* | **Closer to KJV than KJV is to BBE** |

---

## 3. Most Similar & Most Divergent Books

### Luther 1545 English vs. KJV
- **Most similar:** `1 John` (`60.3%`), `Revelation` (`58.9%`), `Ezra` (`56.3%`), `2 John` (`55.7%`), `John` (`53.8%`)
- **Most divergent:** `Nahum` (`27.2%`), `Psalms` (`31.0%`), `Hosea` (`33.8%`), `Habakkuk` (`34.5%`), `Micah` (`34.9%`)

### Luther 1545 English vs. BBE
- **Most similar:** `Ezra` (`51.9%`), `Revelation` (`50.2%`), `John` (`46.8%`), `Haggai` (`46.1%`), `1 John` (`45.9%`)
- **Most divergent:** `Nahum` (`25.5%`), `Psalms` (`27.1%`), `Hosea` (`28.2%`), `Habakkuk` (`29.8%`), `Job` (`31.2%`)

### KJV vs. BBE *(baseline)*
- **Most similar:** `Ezra` (`66.4%`), `1 Chronicles` (`64.2%`), `Nehemiah` (`61.2%`), `Haggai` (`58.4%`), `Joshua` (`55.6%`)
- **Most divergent:** `3 John` (`35.1%`), `Nahum` (`35.4%`), `Job` (`36.2%`), `1 Peter` (`36.7%`), `2 Peter` (`37.6%`)

---

## 4. Illustrative Side-by-Side Verses

| Ref | Luther 1545 English | KJV (1769) | BBE (1949/1964) |
| :--- | :--- | :--- | :--- |
| **Genesis 1:1** | In the beginning God created heaven and earth. | In the beginning God created the heaven and the earth. | At the first God made the heaven and the earth. |
| **Psalms 23:1** | A Psalm of Dauid. The LORD is my shepherd; I will lack nothing. | A Psalm of David. The Lord is my shepherd; I shall not want. | The Lord takes care of me as his sheep; I will not be without any good thing. |
| **Romans 3:28** | So we hold it now, that a human become righteous without the works of the Law, through faith alone. | Therefore we conclude that a man is justified by faith without the deeds of the law. | For this reason, then, a man may get righteousness by faith without the works of the law. |
| **John 1:1** | In the beginning was the Word, and the Word was with God, and God was the Word. | In the beginning was the Word, and the Word was with God, and the Word was God. | From the first he was the Word, and the Word was in relation with God and was God. |
| **1 John 5:7** | For there are three who testify on earth: the Spirit, and the water, and the blood, | For there are three that bear record in heaven, the Father, the Word, and the Holy Ghost: and these three are one. | And the Spirit is the witness, because the Spirit is true. |
| **1 John 5:8** | and the three are together. | And there are three that bear witness in earth, the spirit, and the water, and the blood: and these three agree in one. | There are three witnesses, the Spirit, the water, and the blood: and all three are in agreement. |

### Why Those Differences Matter
- **`Romans 3:28`** preserves Luther's exact *`gerecht werde`* (`"become righteous"`, not *"justified"*) and *`alleine durch den Glauben`* (`"through faith alone"`).
- **`John 1:1`** keeps Luther's exact German word order *`vnd Gott war das Wort`* (`"and God was the Word"`).
- **`1 John 5:7–8`** preserves Luther's **absence of the Comma Johanneum**, matching the 1545 Wittenberg print rather than the later KJV *Textus Receptus* reading.
- **`Psalms 23:1`** retains printed **`Dauid`** and literal *`Mir wird nichts mangeln`* (`"I will lack nothing"`).

---

## 5. Sources Used for Public-Domain Baselines

Both comparison corpora are Public Domain translations retrieved from [`scrollmapper/bible_databases`](https://github.com/scrollmapper/bible_databases) and kept strictly **outside** this repository:
- **KJV:** King James Version (1769) — `formats/json/KJV.json`
- **BBE:** 1949/1964 Bible in Basic English — `formats/json/BBE.json`

---

## 6. Measuring Against **NKJV** and **NIV** Locally

Both **NKJV** (© 1982 Thomas Nelson, Inc.) and **NIV** (© 1978, 1984, 2011 Biblica, Inc.) are **copyrighted translations**, so their texts cannot be scraped, bundled, or redistributed in an MIT-licensed public repository.

If you have a licensed local copy in either `scrollmapper` JSON format or plain-text `Book C:V Text` format (one verse per line), you can compute the exact same percentages locally in under a minute using [`compare_translations.py`](../compare_translations.py):

```powershell
# Using plain-text format ("Genesis 1:1 In the beginning...")
py compare_translations.py --txt path\to\NKJV.txt --name NKJV --json-out nkjv_results.json
py compare_translations.py --txt path\to\NIV.txt  --name NIV  --json-out niv_results.json

# Or using scrollmapper-style JSON format
py compare_translations.py --json path\to\NKJV.json --name NKJV
py compare_translations.py --json path\to\NIV.json  --name NIV
```
