# Luther 1545 (*Letzte Hand*) English Translation — Reviewer Packet (`v1.0.0`)

**Complete 76-Book First Draft Open for Scholarly & Community Review**

| Field | Details |
| :--- | :--- |
| **Project / Translator** | Kyle Steinkopf (Kaiotei) · **[1333 Covenant](https://1333covenant.com)** |
| **Contact (Email)** | **`kyle@1333covenant.com`** *(no GitHub account required)* |
| **Repository & Snapshot** | [`Kaiotei/luther1545-english`](https://github.com/Kaiotei/luther1545-english) · Tag **`v1.0.0`** |
| **Live Bilingual Reader** | https://1333covenant.com/bible/luther1545/ |
| **Source Text** | Zefania XML `LUT.1545.LH` / CrossWire `GerLut1545lh` (Public Domain) + Hans Lufft 1545 Wittenberg scans ([`bibliagermanica10000vari`](https://archive.org/details/bibliagermanica10000vari)) |
| **License** | MIT License (English translation, tooling, docs); 1545 German source is Public Domain |

---

## 1. One-Page Summary

This packet introduces **`v1.0.0`**, a **complete 76-book first draft** of Martin Luther's final self-revised Bible (**1545 *Biblia Deudsch / Letzte Hand***) rendered directly into modern English without consulting or conforming to any existing English Bible (`USER_LAW.txt`).

- **Scope:** `76` books (`39` Old Testament, `27` New Testament, `10` Apocrypha), `1,338` chapters, `35,764` verses, `3,671` translated Luther marginal study notes, and `2,335` preserved cross-references.
- **How It Was Made:** Initial chapter-by-chapter drafting used **Claude, Kilo Code, and Grok chat** under strict governance rules (`USER_LAW.txt` > `MASTER_INSTRUCTION.txt` > `GLOSSARY.txt` > `ORTHOGRAPHY.txt`). Multi-pass auditing, bulk-edit regression sweeps, and 1545 print-scan checks used **Gemini / Antigravity** and custom read-only Python tooling (`.agents/skills/luther1545-accuracy-audit/`).
- **Honest QA Scope:** **`0` automated failures** across all `1,338` chapters (`check.py --all`), **`33/33`** kit tests + **`4/4`** audit-pipeline tests passing, and **`41` of `1,338` chapters** audited line-by-line against the German and Wittenberg 1545 scans. **Independent human review by Germanists, theologians, pastors, and bilingual readers is the essential next step.**

### Intentional Conventions (Please Don't Flag as Typos)
- **No English Bible harmonization:** Literal wording from Luther's 1545 German is retained even when unfamiliar (e.g., *Romans 3:28* `"that a human become righteous"` keeps the German subjunctive *werde*; *1 John 5:7–8* omits the *Comma Johanneum*).
- **Divine name:** `HERR / HERRN / HERRE` → **`LORD`**, while `HErr / Herr` → **`Lord` / `lord`**.
- **Theological terms:** `allein/alleine` → **`alone`**, `rechtfertigen` → **`justify`**, `gerecht werden` → **`become righteous`**, `Busse` → **`repentance`** (never *penance*), `Gemeine` → **`congregation`** (*church* only for `Kirche`), `Mensch(en)` → **`human(s)`** (*son of man* preserved).
- **Proper names & places:** `Dauid`, `Jsaias`, `Elias`, `Mose` (printed `Mose`), **`Jhesus` / `Christ`** (oblique Latin endings `Jhesu`/`Jhesum`/`Christi`/`Christum`/`Christo` normalized in `v1.0.0`). Printed German place names **`Egypten`** (`90` chapters) and **`Moren` / `Morenland`** (`3` chapters) are currently retained pending reviewer consensus.

### What Kind of Review We Need Most
1. **Early New High German (ENHG) accuracy (`T1`/`T2`):** False friends, dropped clauses, misread idioms, or tense slips (apocopated weak preterites).
2. **Luther's marginal notes (`NOTE`):** Accuracy of translated German and Latin study notes, especially theological terms.
3. **1545 Wittenberg print-scan verification (`P1`/`P2`):** Checking suspicious XML words directly on Archive.org JPEG scans (`n{N}_w1800.jpg`, never OCR alone).
4. **Convention feedback:** Input on retaining vs. anglicizing `Egypten`/`Morenland` and `Dauid`/`Jsaias`/`Jhesus` for eventual publication.

### How to Send Feedback (No GitHub Required)
Email **`kyle@1333covenant.com`** with subject `Luther 1545 Review — [Book Chapter]`, using this 3-line template (even a single verse helps):

```text
Reference: Romans 3:28 (or Genesis 1:2 NOTE#1)
Issue / Proposed Fix: [describe the issue and suggested English]
Source / Scan Note (optional): [1545 German wording or Archive.org n{N} page]
```

Prefer GitHub? Open an issue at **https://github.com/Kaiotei/luther1545-english/issues**.

> **Disclaimer:** This is an ongoing project and I am inviting English speakers and German speakers of many backgrounds to run independent audits, as well as religious leaders and organizations, as to keep improving to an acceptable end result at some point in the future. *Soli Deo gloria.*

---

## Sample: Genesis 1 (*1 Mose 1*) — 1545 Scan [n22–n23](https://archive.org/details/bibliagermanica10000vari/page/n22/mode/2up)

| V | 1545 German (`source/`) | Modern English (`output/`) |
| ---: | :--- | :--- |
| **1** | AM anfang schuff Gott Himel vnd Erden. | In the beginning God created heaven and earth. |
| **2** | Vnd die Erde war wüst vnd leer / vnd es war finster auff der Tieffe / Vnd der Geist Gottes schwebet auff dem Wasser. | And the earth was waste and empty, and it was dark upon the deep, and the Spirit of God hovered upon the water. |
| | *NOTE (DE): Wind ist da zumal noch nicht gewest / darumb mus es den heiligen Geist deuten.* | **NOTE (EN):** Wind was not there yet at that time, therefore it must mean the Holy Spirit. |
| | | *XREF: Joh. 1.; Col. 1.; Ebre. 11.; Psal. 33.* |
| **3** | VND Gott sprach / Es werde Liecht / Vnd es ward Liecht. | And God said, Let there be light. And there was light. |
| | *NOTE (DE): Liecht.* | **NOTE (EN):** Light. |
| **4** | Vnd Gott sahe / das das Liecht gut war / Da scheidet Gott das Liecht vom Finsternis / | And God saw that the light was good. Then God separated the light from the darkness, |
| | *NOTE (DE): Das ist / nütz / fein / köstlich.* | **NOTE (EN):** That is, useful, fine, precious. |
| **5** | vnd nennet das liecht / Tag / vnd die finsternis / Nacht. Da ward aus abend vnd morgen der erste Tag. | and named the light Day, and the darkness Night. Then from evening and morning came the first day. |
| | *NOTE (DE): I.* | **NOTE (EN):** I. |
| **6** | VND Gott sprach / Es werde eine Feste zwischen den Wassern / vnd die sey ein Vnterscheid zwischen den Wassern. | And God said, Let there be a firm structure between the waters, and let it be a distinction between the waters. |
| | *NOTE (DE): Feste. Himel.* | **NOTE (EN):** Firm structure. Heaven. |
| **7** | Da machet Gott die Feste / vnd scheidet das wasser vnter der Festen / von dem wasser vber der Festen / Vnd es geschach also. | Then God made the firm structure, and separated the water under the firm structure from the water above the firm structure. And it happened so. |
| **8** | Vnd Gott nennet die Festen / Himel. Da ward aus abend vnd morgen der ander Tag. | And God named the firm structure Heaven. Then from evening and morning came the second day. |
| | *NOTE (DE): II.* | **NOTE (EN):** II. |
| **9** | VND Gott sprach / Es samle sich das Wasser vnter dem Himel / an sondere Örter / das man das Trocken sehe / Vnd es geschach also. | And God said, Let the water under the heaven gather itself to separate places, so that one may see the dry. And it happened so. |
| | *NOTE (DE): Erde. Meer.* | **NOTE (EN):** Earth. Sea. |
| **10** | Vnd Gott nennet das trocken / Erde / vnd die samlung der Wasser nennet er / Meer. Vnd Gott sahe das es gut war. | And God named the dry, Earth, and the gathering of the waters he named Sea. And God saw that it was good. |
| **11** | VND Gott sprach / Es lasse die Erde auffgehen Gras vnd Kraut / das sich besame / vnd fruchtbare Bewme / da ein jglicher nach seiner art Frucht trage / vnd habe seinen eigen Samen bey jm selbs / auff Erden / Vnd es geschach also. | And God said, Let the earth send up grass and plants that seed themselves, and fruitful trees, each bearing fruit according to its kind and having its own seed in itself, upon the earth. And it happened so. |
| | *NOTE (DE): Gras. Kraut. Bewme.* | **NOTE (EN):** Grass. Plants. Trees. |
| **12** | Vnd die Erde lies auffgehen / Gras vnd Kraut / das sich besamet / ein jglichs nach seiner art / vnd Bewme die da Frucht trugen / vnd jren eigen Samen bey sich selbs hatten / ein jglicher nach seiner art. Vnd Gott sahe das es gut war. | And the earth sent up grass and plants that seeded themselves, each according to its kind, and trees that bore fruit and had their own seed in themselves, each according to its kind. And God saw that it was good. |
| **13** | Da ward aus abend vnd morgen der dritte Tag. | Then from evening and morning came the third day. |
| | *NOTE (DE): III.* | **NOTE (EN):** III. |
| **14** | VND Gott sprach / Es werden Liechter an der Feste des Himels / vnd scheiden tag vnd nacht / vnd geben / Zeichen / Zeiten / Tage vnd Jare / | And God said, Let there be lights on the firm structure of heaven, and let them separate day and night, and give signs, seasons, days, and years, |
| | *NOTE (DE): Sonn. Mond. Sterne.* | **NOTE (EN):** Sun. Moon. Stars. |
| | *NOTE (DE): Lentz / Sommer / Herbst / Winter.* | **NOTE (EN):** Spring, summer, autumn, winter. |
| **15** | vnd seien Liechter an der Feste des Himels / das sie scheinen auff Erden / Vnd es geschach also. | and let them be lights on the firm structure of heaven, so that they shine upon the earth. And it happened so. |
| **16** | Vnd Gott machet zwey grosse Liechter / ein gros Liecht / das den Tag regiere / vnd ein klein Liecht / das die Nacht regiere / dazu auch Sternen. | And God made two great lights, a great light to rule the day, and a small light to rule the night, and the stars as well. |
| **17** | Vnd Gott setzt sie an die Feste des Himels / das sie schienen auff die Erde | And God set them on the firm structure of heaven, so that they would shine upon the earth |
| **18** | vnd den Tag vnd die Nacht regierten / vnd scheideten Liecht vnd Finsternis. Vnd Gott sahe das es gut war. | and rule the day and the night, and separate light and darkness. And God saw that it was good. |
| **19** | Da ward aus abend vnd morgen der vierde Tag. | Then from evening and morning came the fourth day. |
| | *NOTE (DE): IIII.* | **NOTE (EN):** IIII. |
| **20** | VND Gott sprach / Es errege sich das Wasser mit webenden vnd lebendigen Thieren / vnd mit Geuogel / das auff Erden vnter der Feste des Himels fleuget. | And God said, Let the water stir itself with moving and living animals, and with birds that fly upon the earth under the firm structure of heaven. |
| | *NOTE (DE): Fisch. Vogel.* | **NOTE (EN):** Fish. Bird. |
| **21** | Vnd Gott schuff grosse Walfische vnd allerley Thier / das da lebt vnd webt / vnd vom Wasser erreget ward / ein jglichs nach seiner art / vnd allerley gefidderts Geuogel / ein jglichs nach seiner art / Vnd Gott sahe das es gut war. | And God created great whales and every kind of animal that lives and moves, and was stirred up from the water, each according to its kind, and every kind of feathered bird, each according to its kind. And God saw that it was good. |
| **22** | Vnd Gott segnet sie / vnd sprach / Seid fruchtbar vnd mehret euch vnd erfüllet das Wasser im Meer / Vnd das Geuogel mehre sich auff Erden. | And God blessed them, and said, Be fruitful and multiply and fill the water in the sea, and let the birds multiply upon the earth. |
| **23** | Da ward aus abend vnd morgen der fünffte Tag. | Then from evening and morning came the fifth day. |
| | *NOTE (DE): V.* | **NOTE (EN):** V. |
| **24** | VND Gott sprach / Die Erde bringe erfür lebendige Thier / ein jglichs nach seiner art / Vieh / Gewürm vnd Thier auff Erden / ein jglichs nach seiner art / Vnd es geschach also. | And God said, Let the earth bring forth living animals, each according to its kind, livestock, vermin, and animals upon the earth, each according to its kind. And it happened so. |
| | *NOTE (DE): Vieh. Gewürm. Thier auff Erden.* | **NOTE (EN):** Livestock. Vermin. Animals upon the earth. |
| **25** | Vnd Gott machet die Thier auff Erden / ein jglichs nach seiner art / vnd das Vieh nach seiner art / vnd allerley Gewürm auff Erden / nach seiner art. Vnd Gott sah das es gut war. | And God made the animals upon the earth, each according to its kind, and the livestock according to its kind, and every kind of vermin upon the earth, according to its kind. And God saw that it was good. |
| **26** | VND Gott sprach / Lasst vns Menschen machen / ein Bild / das vns gleich sey / Die da herrschen vber die Fisch im Meer / vnd vber die Vogel vnter dem Himel / vnd vber das Vieh / vnd vber die gantzen Erde / vnd vber alles Gewürm das auff Erden kreucht. | And God said, Let us make humans, an image that is like us, who shall rule over the fish in the sea, and over the birds under the heaven, and over the livestock, and over the whole earth, and over all the vermin that crawls upon the earth. |
| **27** | VND Gott schuff den Menschen jm zum Bilde / zum Bilde Gottes schuff er jn / Vnd schuff sie ein Menlin vnd Frewlin. | And God created the human as an image for himself; as the image of God he created him. And he created them a male and a female. |
| **28** | Vnd Gott segnet sie / vnd sprach zu jnen / Seid fruchtbar vnd mehret euch vnd füllet die Erden / vnd macht sie euch vnterthan. Vnd herrschet vber Fisch im Meer / vnd vber Vogel vnter dem Himel / vnd vber alles Thier das auff Erden kreucht. | And God blessed them, and said to them, Be fruitful and multiply and fill the earth, and make it subject to you. And rule over the fish in the sea, and over the birds under the heaven, and over every animal that crawls upon the earth. |
| | *NOTE (DE): Was jr bawet vnd erbeitet auff dem Lande / das sol ewr eigen sein / vnd die Erde sol euch hierin dienen / tragen vnd geben.* | **NOTE (EN):** Whatever you cultivate and work on the land, that shall be your own, and in this the earth shall serve you, bear, and give. |
| | | *XREF: Matt. 19.* |
| **29** | VND Gott sprach / Sehet da / Jch hab euch gegeben allerley Kraut / das sich besamet auff der gantzen Erden / vnd allerley fruchtbare Bewme / vnd Bewme die sich besamen / zu ewr Speise / | And God said, See, I have given you every kind of plant that seeds itself upon the whole earth, and every kind of fruitful tree, and trees that seed themselves, for your food, |
| | *NOTE (DE): Speise fur den Menschen vnd Thier etc.* | **NOTE (EN):** Food for the human and animal, etc. |
| **30** | vnd aller Thiere auff Erden / vnd allen Vogeln vnter dem Himel / vnd allem Gewürm das das Leben hat auff Erden / das sie allerley grün Kraut essen / Vnd es geschach also | and to all the animals upon the earth, and to all the birds under the heaven, and to all the vermin that has life upon the earth, that they eat every kind of green plant. And it happened so. |
| **31** | Vnd Gott sahe an alles was er gemacht hatte / Vnd sihe da / es war seer gut. Da ward aus abend vnd morgen der sechste Tag. | And God looked at everything that he had made, and see, it was very good. Then from evening and morning came the sixth day. |

---

## Sample: Psalm 23 (*Der 23. Psalm*) — 1545 Scan [n604](https://archive.org/details/bibliagermanica10000vari/page/n604/mode/2up)

| V | 1545 German (`source/`) | Modern English (`output/`) |
| ---: | :--- | :--- |
| **1** | Ein Psalm Dauids. DER HERR ist mein Hirte / Mir wird nichts mangeln. | A Psalm of Dauid. The LORD is my shepherd; I will lack nothing. |
| | *NOTE (DE): Jesai. 40.; Jere. 23.; Ezech. 34.; Johan. 10.; 1. Pet. 2.* | **NOTE (EN):** See Jesai. 40.; Jere. 23.; Ezech. 34.; Johan. 10.; 1. Pet. 2. |
| **2** | Er weidet mich auff einer grünen Awen / Vnd füret mich zum frisschen Wasser. | He pastures me on a green meadow, and leads me to the fresh water. |
| **3** | Er erquicket meine Seele / er füret mich auff rechter Strasse / Vmb seines Namens willen. | He refreshes my soul; he leads me on the right road for the sake of his name. |
| **4** | VNd ob ich schon wandert im finstern Tal / fürchte ich kein Vnglück / Denn du bist bey mir / Dein Stecken vnd Stab trösten mich. | And even if I walked in the dark valley, I fear no misfortune; for you are with me; your rod and staff comfort me. |
| **5** | DV bereitest fur mir einen Tisch gegen meine Feinde / Du salbest mein Heubt mit öle / Vnd schenckest mir vol ein. | You prepare a table before me in the face of my enemies; you anoint my head with oil, and pour me full. |
| **6** | Gutes vnd Barmhertzigkeit werden mir folgen mein leben lang / Vnd werde bleiben im Hause des HERRN jmerdar. | Good and mercy will follow me all my life long, and I will remain in the house of the LORD continually. |

---

## Sample: Isaiah 53 (*Jesaia 53*) — 1545 Scan [n774–n775](https://archive.org/details/bibliagermanica10000vari/page/n774/mode/2up)

| V | 1545 German (`source/`) | Modern English (`output/`) |
| ---: | :--- | :--- |
| **1** | ABer wer gleubt vnser Predigt? vnd wem wird der Arm des HERRN offenbaret? | But who believes our preaching? And to whom is the arm of the LORD revealed? |
| **2** | Denn er scheusst auff fur Jm / wie ein Reiss / vnd wie eine Wurtzel aus durrem Erdreich / Er hat keine gestalt noch schöne / Wir sahen jn / Aber da war keine Gestalt die vns gefallen hette. | For he shoots up before him like a sprig, and like a root out of dry ground. He has no form nor beauty; we saw him, but there was no form that would have pleased us. |
| **3** | Er war der aller verachtest / vnd vnwerdest / voller schmertzen vnd kranckheit / Er war so veracht / das man das angesicht fur jm verbarg / Darumb haben wir jn nichts geacht. | He was the most despised of all and most worthless, full of pains and sickness. He was so despised that one hid the face from him; therefore we esteemed him as nothing. |
| | | *XREF: Joh. 12; Rom. 10.* |
| **4** | Fvrwar er trug vnser kranckheit / vnd lud auff sich vnser Schmertzen / Wir aber hielten Jn fur den / der geplagt vnd von Gott geschlagen vnd gemartert were. | Truly he bore our sickness and loaded our pains on himself. But we held him for one who was plagued and struck by God and tormented. |
| **5** | Aber er ist vmb vnser Missethat willen verwundet / vnd vmb vnser Sunde willen zuschlagen / Die Straffe ligt auff Jm / Auff das wir Friede hetten / Vnd durch seine Wunden sind wir geheilet. | But he is wounded for the sake of our misdeed, and smitten for the sake of our sin. The punishment lies on him, so that we might have peace, and through his wounds we are healed. |
| **6** | WJr giengen alle in der jrre / wie Schafe / ein jglicher sahe auff seinen weg / Aber der HERR warff vnser aller Sünde auff jn. | We all went astray like sheep; each one looked to his own way. But the LORD cast the sin of us all on him. |
| | | *XREF: Math. 8; 1. Pet. 2.* |
| **7** | DA er gestrafft vnd gemartert ward / thet er seinen Mund nicht auff / wie ein Lamb das zur Schlachtbanck gefurt wird / vnd wie ein Schaf / das erstummet fur seinem Scherer / vnd seinen mund nicht auff thut. | When he was punished and tormented, he did not open his mouth, like a lamb that is led to the slaughter bench, and like a sheep that falls dumb before its shearer and does not open its mouth. |
| | | *XREF: Mat. 27; Joh. 1; Act. 8; 1. Cor. 5.* |
| **8** | ER ist aber aus der Angst vnd Gericht genomen / Wer wil seines Lebens lenge aus reden? Denn er ist aus dem Lande der Lebendigen weggerissen / da er vmb die Missethat meines Volcks geplagt war. | But he is taken out of anguish and judgment; who will tell out the length of his life? For he is torn away out of the land of the living, since he was plagued for the misdeed of my people. |
| **9** | Vnd er ist begraben wie die Gottlosen / vnd gestorben wie ein Reicher / wie wol er niemand vnrecht gethan hat / noch betrug in seinem Munde gewest ist? | And he is buried like the godless, and died like a rich man, although he has done no one wrong, nor has deceit been in his mouth? |
| | *NOTE (DE): Der sein thun auff Reichtum setzt / das ist ein Gottloser.* | **NOTE (EN):** Whoever sets his doing on riches, that is a godless one. |
| **10** | Aber der HERR wolt jn also zuschlagen mit Kranckheit. Wenn er sein Leben zum Schuldopffer gegeben hat / so wird er Samen haben / vnd in die lenge leben / vnd des HERRN Fürnemen wird durch seine Hand fort gehen. | But the LORD would so smite him with sickness. When he has given his life as a guilt offering, he will have seed and live long, and the purpose of the LORD will go forward through his hand. |
| | *NOTE (DE): Das ist / sein wille vnd werck / das er im sinn hat / nemlich die Erlösung der Menschen.* | **NOTE (EN):** That is, his will and work which he has in mind, namely the redemption of humans. |
| | | *XREF: 1. Pet. 2.* |
| **11** | Darumb das seine Seele geerbeitet hat / wird er seine Lust sehen / vnd die Fülle haben. Vnd durch sein Erkentnis wird er / mein Knecht / der Gerechte / viel gerecht machen / Denn er tregt jre sünde. | Because his soul has labored, he will see his delight and have the fullness. And through his knowledge he, my servant, the Righteous One, will make many righteous; for he bears their sin. |
| **12** | Darumb wil ich jm grosse Menge zur Beute geben / vnd er sol die Starcken zum Raube haben / Darumb das er sein Leben in tod gegeben hat / Vnd den Vbelthetern gleich gerechent ist / Vnd er vieler sunde getragen hat / Vnd fur die Vbeltheter gebeten. | Therefore I will give him a great multitude as spoil, and he shall have the strong as prey, because he has given his life into death, and is reckoned equal with the evildoers, and he has borne the sin of many, and prayed for the evildoers. |
| | | *XREF: Mar. 15; Luc. 22.* |

---

## Sample: Romans 3 (*Römer 3*) — 1545 Scan [n1384–n1387](https://archive.org/details/bibliagermanica10000vari/page/n1384/mode/2up)

| V | 1545 German (`source/`) | Modern English (`output/`) |
| ---: | :--- | :--- |
| **1** | WAS haben denn die Jüden vorteils? Oder was nützet die Beschneitung? | What advantage, then, do the Jews have? Or of what use is circumcision? |
| **2** | Zwar fast viel. Zum ersten / Jnen ist vertrawet / was Gott geredt hat. | Indeed, very much. First, what God has spoken is entrusted to them. |
| **3** | Das aber etliche nicht gleuben an dasselbige / was ligt daran? Solt jrer vnglaube Gottes glaube auffheben? | But that some do not believe in that same thing, what does it matter? Should their unbelief abolish God's faith? |
| **4** | Das sey ferne. Es bleibe viel mehr also / Das Gott sey warhafftig / Vnd alle Menschen falsch. Wie geschrieben stehet / Auff das du gerecht seiest in deinen worten / vnd vberwindest / wenn du gerichtet wirst. | Let that be far. Let it rather stay thus, that God is truthful, and all humans false. As it is written, so that you may be righteous in your words, and overcome when you are judged. |
| | *NOTE (DE): Gott helt gewis / Wer aber auff Menschen trawet / der feilet.* | **NOTE (EN):** God holds firm, certainly. But whoever trusts in humans fails. |
| | | *XREF: Psal. 116; Psal. 51.* |
| **5** | JSts aber also / das vnser vngerechtigkeit Gottes gerechtigkeit preiset / was wollen wir sagen? Jst denn Gott auch vngerecht / das er darüber zürnet? (Jch rede also auff Menschen weise) | But if it is so, that our unrighteousness praises God's righteousness, what shall we say? Is God then also unrighteous, that he is angry about it? (I speak thus in a human way) |
| **6** | Das sey ferne. Wie köndte sonst Gott die welt richten? | Let that be far. How else could God judge the world? |
| **7** | Denn so die warheit Gottes durch meine Lügen / herrlicher wird zu seinem preis / Warumb solt ich denn noch als ein Sünder gerichtet werden? | For if the truth of God, through my lies, becomes more glorious, to his praise, why should I still be judged as a sinner? |
| | *NOTE (DE): Dauid spricht Dir allein habe ich gesündigt vnd vbel fur dir gethan / Auff das du gerecht seiest / in deinen worten / vnd vberwindest wenn du gerichtet wirst etc. Das lautet / als solte man sünde thun / auff das Gott gerecht sey / wie hie S. Paulus auch anzeiget / Vnd ist doch nicht also. Sondern wir sollen die sünde erkennen / die vns Gott schuld gibt / auff das er also in seinem Gesetze warhafftig vnd gerecht bekennet werde. Aber vber diesem erkentnis zancken die Werckheiligen mit Gott vnd wollen jre werck nicht sünde sein lassen / vnd mus also Gott jr Lügener vnd in seinen worten gerichtet sein. So wil nu S. Paulus / Das nicht die sünde Gott preisen (Sonst were es besser sündigen denn gutes thun) sondern der sünden bekenntnis preiset Gott vnd seine gnade. Also bleibt Gott warhafftig / vnd alle Menschen lügenhafftig / die solches nicht bekennen wollen / vnd jr vnglaube macht Gottes glaube nicht zu nicht / Denn er gewinnet doch / vnd bleibet warhafftig.* | **NOTE (EN):** Dauid says, Against you alone have I sinned and done evil before you, so that you may be righteous in your words, and overcome when you are judged, and so on. That sounds as if one should commit sin so that God may be righteous, as St. Paulus also indicates here. And yet it is not so. Rather, we should acknowledge the sin that God charges to us, so that he may thus be confessed truthful and righteous in his Law. But over this acknowledgment the work-saints quarrel with God and will not let their works be sin, and so God must be their liar and be judged in his words. So St. Paulus now means that it is not the sins that praise God (otherwise it would be better to sin than to do good), but the confession of sin praises God and his grace. Thus God remains truthful, and all humans liars, who will not confess this, and their unbelief does not make God's faith nothing, for he wins nonetheless and remains truthful. |
| **8** | Vnd nicht viel mehr also thun (wie wir gelestert werden / vnd wie etliche sprechen / das wir sagen sollen) Lasset vns vbel thun / auff das gutes daraus kome? Welcher verdamnis ist gantz recht. | And should we not rather do thus (as we are slandered, and as some say that we should say), Let us do evil, so that good may come of it? Their damnation is entirely right. |
| **9** | WAs sagen wir denn nu? Haben wir einen vorteil? Gar keinen. Denn wir haben droben beweiset / das beide Jüden vnd Griechen alle vnter der sünde sind / | What then do we say now? Do we have an advantage? None at all. For we have shown above that both Jews and Greeks are all under sin, |
| **10** | Wie denn geschrieben stehet / Da ist nicht der gerecht sey / auch nicht einer / | As it is written, There is not one who is righteous, not even one, |
| **11** | da ist nicht der verstendig sey / da ist nicht / der nach Gott frage. | there is not one who is understanding, there is not one who asks after God. |
| **12** | Sie sind alle abgewichen / vnd alle sampt vntüchtig worden / Da ist nicht der gutes thu / auch nicht einer. | They have all turned aside, and all together have become useless. There is not one who does good, not even one. |
| **13** | Jr Schlund ist ein offen grab / mit jren Zungen handeln sie trüglich / Otterngifft ist vnter jren Lippen. | Their throat is an open grave; with their tongues they deal deceitfully; adder's poison is under their lips. |
| **14** | Jr mund ist vol fluchens vnd bitterkeit / | Their mouth is full of cursing and bitterness, |
| **15** | Jr füsse sind eilend blut zuuergiessen. | their feet are swift to shed blood. |
| **16** | Jn jren wegen ist eitel vnfal vnd hertzleid / | In their ways is nothing but misfortune and heart-sorrow, |
| **17** | vnd den weg des Friedes wissen sie nicht / | and the way of peace they do not know. |
| **18** | Es ist keine furcht Gottes fur jren augen. Psal. 14; Psal. 5; Psal. 140; Psal. 10; Prou. 1; Jesa. 59; Psal. 36. | There is no fear of God before their eyes. Psal. 14; Psal. 5; Psal. 140; Psal. 10; Prou. 1; Jesa. 59; Psal. 36. |
| **19** | WJr wissen aber das / was das Gesetz saget / das saget es denen / die vnter dem Gesetz sind / Auff das aller Mund verstopffet werde / vnd alle welt Gott schüldig sey / | But we know this, that whatever the Law says, it says to those who are under the Law, so that every mouth may be stopped, and the whole world stand guilty to God, |
| **20** | Darumb / das kein Fleisch durch des Gesetzes werck fur jm gerecht sein mag. Denn durch das Gesetze kompt erkentnis der Sünde. | Therefore, because no flesh can be righteous before him by the works of the Law. For through the Law comes the knowledge of sin. |
| **21** | NV aber ist on zuthun des gesetzes / die Gerechtigkeit / die fur Gott gilt / offenbaret vnd bezeuget / durch das Gesetz vnd die Propheten. | But now, without any adding of the Law, the righteousness that avails before God is revealed and witnessed, through the Law and the Prophets. |
| **22** | Jch sage aber von solcher gerechtigkeit fur Gott / die da kompt durch den glauben an Jhesum Christ / zu allen vnd auff alle / die da gleuben. | But I speak of such righteousness before God, which comes through faith in Jhesus Christ, to all and upon all who believe. |
| **23** | DEnn es ist hie kein vnterscheid / Sie sind allzumal Sünder / vnd mangeln des Rhumes / den sie an Gott haben sollen / | For there is no distinction here. They are, all together, sinners, and lack the glory that they ought to have in God, |
| | *NOTE (DE): Merck dis / da er saget (Sie sind alle sünder etc.) Jst das Heubtstück vnd der Mittelplatz dieser Epist. vnd der gantzen Schrifft / nemlich / Das alles sünde ist / was nicht durch das blut Christi erlöset / im glauben gerecht wird. Darumb fasse diesen Text wol / denn hie ligt darnider aller werck verdienst vnd rhum / wie er selbst hie saget / vnd bleibet al lein lauter Gottes gnade vnd ehre.* | **NOTE (EN):** Mark this, where he says (They are all sinners, and so on). This is the chief piece and the center of this epistle and of the whole Scripture, namely, that everything is sin which is not redeemed through the blood of Christ and becomes righteous in faith. Therefore take hold of this text well, for here lies overthrown all merit and glory of works, as he himself says here, and there remains, alone, the pure grace and honor of God. |
| **24** | Vnd werden on verdienst gerecht aus seiner Gnade / durch die Erlösung / so durch Christo Jhesu geschehen ist / | and become righteous without merit by his grace, through the redemption that has come about through Christ Jhesus, |
| **25** | Welchen Gott hat furgestellet zu einem Gnadenstuel / durch den glauben in seinem Blut / Da mit er die Gerechtigkeit / die fur jm gilt / darbiete / in dem / das er SVNDE VERGJBT / welche bis an her blieben war / vnter göttlicher gedult / | whom God has set before as a throne of grace, through faith in his blood, so that he might present the righteousness that avails before him, in that he forgives sin, which until now had remained under divine patience, |
| | *NOTE (DE): Die sünde kundte weder Gesetz noch kein gut werck wegnemen / Es muste Christus vnd die Vergebung thun.* | **NOTE (EN):** Neither the Law nor any good work could take sin away. Christus and forgiveness had to do it. |
| **26** | Auff das er zu diesen zeiten darböte die Gerechtigkeit / die fur jm gilt / Auff das er allein Gerecht sey / vnd gerecht mache den / der da ist des glaubens an Jhesu. | so that he might present, at these times, the righteousness that avails before him, so that he alone may be righteous, and make righteous the one who is of faith in Jhesus. |
| **27** | Wo bleibt nu der Rhum? Er ist aus / Durch welch Gesetz? durch der werck gesetz? Nicht also / Sondern durch des glaubens gesetz. | Where does the boast remain now? It is out. Through what Law? Through the law of works? Not so, but through the law of faith. |
| **28** | So halten wir es nu / Das der Mensch gerecht werde / on des Gesetzes werck / alleine durch den Glauben. | So we hold it now, that a human become righteous without the works of the Law, through faith alone. |
| **29** | Oder ist Gott alleine der Jüden Gott? Jst er nicht auch der Heiden Gott? Ja freilich auch der Heiden Gott. | Or is God the God of the Jews alone? Is he not also the God of the Gentiles? Yes, indeed, of the Gentiles also. |
| **30** | Sintemal es ist ein einiger Gott / der da gerecht machet die Beschneitung aus dem glauben / vnd die Vorhaut durch den glauben. | Since there is one single God, who makes righteous the circumcision by faith, and the foreskin through faith. |
| **31** | Wie? Heben wir denn das Gesetz auff / durch den glauben? Das sey ferne / sondern wir richten das Gesetz auff. | What? Do we then do away with the Law through faith? Let that be far. Rather, we set the Law upright. |
| | *NOTE (DE): Der Glaube erfüllet alle Gesetze / die werck erfüllen kein titel des Gesetzes.* | **NOTE (EN):** Faith fulfills all the laws; works fulfill not one tittle of the Law. |
