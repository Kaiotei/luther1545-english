# Luther 1545 (*Letzte Hand*) vs. King James Version (1611/1769)

![Luther 1545 vs. King James Version Infographic](luther_1545_vs_kjv.png)

A concise guide to the **eight fundamental differences** between Martin Luther’s 1545 German Bible (*Biblia Deudsch / Letzte Hand*, rendered directly into modern English here) and the King James Version (1611 / 1769 Blayney standard).

> **Important Context:** Under [`USER_LAW.txt`](../USER_LAW.txt), no English Bible was consulted during translation or auditing. Comparisons below are strictly **post-hoc** and show what makes Luther’s 1545 Bible historically, textually, and theologically distinct.

---

## 1. Source Language & Translation Voice
- **Luther 1545:** Translated from Hebrew, Aramaic, and Greek into vivid **16th-century Early New High German (ENHG)** by Martin Luther and his Wittenberg team (*Letzte Hand*, 1545 — the last edition Luther revised himself). This English edition translates **Luther’s German directly** into modern English (`"you"`, `"has"`, `"does"`).
- **KJV (1611/1769):** Produced by **47 Anglican scholars** in six committees into formal **Jacobean English** (`"thou"`, `"thee"`, `"hath"`, `"doth"`), heavily shaped by William Tyndale and the Bishops’ Bible.

## 2. Canon & Book Scope
- **Luther 1545:** **76 books** — 39 Old Testament, 27 New Testament, and **10 Apocrypha** books (printed between the Testaments as *"useful and good to read,"* though not equal to canonical Scripture). Note that in the original 1545 folio, Luther also grouped *Hebrews, James, Jude,* and *Revelation* at the end of the New Testament; our digital kit follows standard `books.json` numbering while preserving the full 76-book text.
- **KJV (standard modern print):** **66 books** (the original 1611 KJV included the Apocrypha, though most modern KJV printings omit it).

## 3. No *Comma Johanneum* (`1 John 5:7–8`)
One of the most famous textual differences in Bible history:

| Verse | Luther 1545 English | KJV (1769) |
| :--- | :--- | :--- |
| **1 John 5:7** | *"For there are three who testify on earth: the Spirit, and the water, and the blood,"* | *"For there are three that bear record in heaven, the Father, the Word, and the Holy Ghost: and these three are one."* |
| **1 John 5:8** | *"and the three are together."* | *"And there are three that bear witness in earth, the spirit, and the water, and the blood: and these three agree in one."* |

Luther deliberately excluded the later Trinitarian gloss (*"in heaven, the Father, the Word, and the Holy Ghost"*), matching the earliest Greek manuscripts and Erasmus’s 1st/2nd editions. Later *GerLut1545* modernizations sometimes inserted it — **this 1545 *Letzte Hand* text does not**.

## 4. Reformation Theological & Lexical Distinctions
Luther made sharp vocabulary choices that modern English editions often flatten:

| Term / Verse | Luther 1545 English | KJV (1769) | Why It Matters |
| :--- | :--- | :--- | :--- |
| **Romans 3:28** | *"become righteous ... **through faith alone**"* | *"is justified **by faith**"* | Preserves Luther’s famous *`alleine durch den Glauben`* and distinguishes *`gerecht werden`* (*become righteous*) from *`rechtfertigen`* (*justify*). |
| **`Gemeine` vs. `Kirche`** | **congregation** vs. **church** | *church* (both) | Luther reserved *`Kirche`* for specific contexts and overwhelmingly used *`Gemeine`* (*gathered congregation*). |
| **`Busse`** | **repentance** | *repentance* | Explicitly excludes sacramental *"penance."* |
| **`Heiland`** | **Savior** | *Saviour* | Luther’s signature Reformation title for Christ (`43×`). |
| **`Widerchrist`** | **Against-Christ** | *antichrist* | Preserves Luther’s literal German compound (*Against-Christ*). |
| **`HERR` vs. `HErr`** | **LORD** vs. **Lord** / **lord** | *LORD* vs. *Lord* | Preserves Luther’s exact capitalization pattern from the 1545 print. |
| **Printed Names** | `Jhesus`, `Dauid`, `Jsaias`, `Elias`, `Mose` | *Jesus, David, Isaiah, Elijah, Moses* | Retains the distinct orthography printed on Luther’s pages. |

## 5. 3,671 Embedded Marginal Study Notes
Unlike modern KJV printings (which carry minimal textual notes), Luther’s 1545 folio is a **live Reformation study Bible** packed with **3,671 marginal glosses** — available standalone in [`compiled/Luther_1545_Notes_Only.pdf`](../compiled/Luther_1545_Notes_Only.pdf). Samples from this translation:
- **Amos 5:21 NOTE:** *"That is, your incense-offering does not please me; I have the snuffles."*
- **Proverbs 19:29 NOTE:** *"Disobedient, loose knaves Master Hans must flog; they surely come to that."*
- **1 John 5:8 NOTE:** *"For Christus' blood, the baptism, and the Holy Spirit testify, confess, and preach the Gospel before the world and in the conscience of each one who believes..."*

## 6. German Versification
Luther follows traditional German numbering — notably counting **Psalm Hebrew superscriptions as verse 1** (shifting subsequent verse numbers by +1 in many Psalms) and splitting certain prophetic chapters differently (`Joel 4` = KJV `Joel 3`, `Malachi 3` combines KJV `3–4`, etc.).

## 7. Earthy Colloquial Idiom vs. Elevated Jacobean Prose
Luther famously listened to *"the mother in the house, the children on the street, and the common man in the market."*
- **Psalms 23:4:** Luther `"dark valley"` (*finstern Tal*) vs. KJV `"valley of the shadow of death"`
- **Psalms 23:5:** Luther `"pour me full"` (*schenkest mir voll ein*) vs. KJV `"my cup runneth over"`
- **John 1:1:** Luther `"and God was the Word"` (*vnd Gott war das Wort*) vs. KJV `"and the Word was God"`

## 8. Quantitative Similarity (66 Canonical Books)
Full data in [`docs/COMPARISON_REPORT.md`](COMPARISON_REPORT.md):
- **Composite Similarity (Luther 1545 vs. KJV):** **`45.65%`** *(baseline KJV vs. BBE: **`47.13%`**)*
- **Exact Normalized Match:** Only **`0.10%`** *(nearly **10× lower** than KJV vs. BBE’s `0.98%`)*
- **Closest section:** **Gospels & Acts (`51.49%`)** — actually closer to KJV than KJV is to BBE (`47.13%`)
- **Most distinct section:** **Wisdom & Poetry (`34.91%`)** — especially `Nahum` (`27.2%`) and `Psalms` (`31.0%`)
