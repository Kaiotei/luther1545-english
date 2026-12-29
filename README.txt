LUTHER 1545 (LETZTE HAND) — DIRECT ENGLISH TRANSLATION KIT

A direct translation of Martin Luther's 1545 German Bible into modern
English, one chapter at a time, then compiled into books and a whole Bible.

USER_LAW.txt is the authority. The user outranks every file here.
Truth outranks readability. No English Bible is a source, a check, a model,
or a target. Luther's German decides each line.


1. FILES
--------
USER_LAW.txt            The law of the translation. Read it first.
MASTER_INSTRUCTION.txt  The fixed instruction for every chapter.
GLOSSARY.txt            Required English for key German terms.
ORTHOGRAPHY.txt         Cheat sheet for Luther's 1545 spelling.
rules.json              Glossary rules check.py enforces (edit to add one).

check.py                The gate. A chapter is done only when it passes.
concord.py              German-to-English concordance, for consistency.
compile.py              Builds book files and a whole-Bible file.
translate.py            Optional xAI API translator (see API_NOTES.txt).
prepare_source.py       Rebuilds source\ from the bundled XML (rarely needed).
kit_common.py           Shared helpers. Not run directly.

source\                 German chapters, e.g. source\45_Romans\ch003.txt
output\                 English chapters, same names, e.g. output\45_Romans\ch003.txt
compiled\               Compiled books and the whole Bible.
logs\                   Working notes per batch: choices, slips, renderings.
tests\                  Self-tests. No API key needed.

Python 3.9 or newer. Standard library only; nothing to install.


2. WHERE AM I?
--------------
py check.py --next            first chapter in working order that is not done
py translate.py --status      chapters done per book

Working order (USER_LAW): Genesis, then the New Testament in books.json
order, then the rest of the Old Testament from Exodus, then the Apocrypha.

Status on 2026-12-02: Genesis through Malachi, the New Testament, and the whole Apocrypha pass
(1338 chapters). The 1545 Bible is finished.


3. THE WORK LOOP
----------------
Ten chapters at a time:

  1. Read the German chapter in source\.
  2. Write the English to the same path under output\:
       one verse per line: {chapter}:{verse} {English}
       NOTE lines translated, under their verse, same order
       XREF lines copied unchanged
       no preamble, no closing remark, no commentary
  3. Run the checker on the batch:
       py check.py --book "2 Corinthians" --range 10-13
  4. Fix every failure. Read every warn line (see below).
  5. Add an entry to the log in logs\: renderings chosen, divine-name
     places, printed slips, anything the user should review.

What check.py fails a chapter for:
  - missing, extra, duplicate, or empty verses; preamble or closing text
  - XREF lines changed; NOTE count different; a line left in German
  - allein / alleine in the German but no "alone" in the English
  - archaic English (thee, thou, ye, hath, doth, saith ...)
  - divine name: HERR / HERRN / HERRE / HERr / HERrn must give LORD;
    LORD where the German has only HErr / Herr is also a failure
  - old-spelling German left in the English (vnd, jr, nicht, Gott, HErr ...)
  - the glossary rules in rules.json, currently:
      Busse is never "penance"; Gnade is not "favor" (Hulde may be);
      "justify" only where the German has rechtfertigen;
      "church" only where the German has Kirche (Gemeine = congregation);
      Heiland is "Savior";
      anbeten is "worship" (not "pray");
      Geschichte(n) is "event(s)/happening(s)" (not "story/stories");
      steupen/gesteupt is "flog/scourge/beat" (not "dust/dusted");
      names stay as printed: Jhesus, Dauid, Jsaias, Elias, Mose
      (not Jesus, David, Isaiah, Elijah, Moses where print has Mose).

What check.py only warns about (warn lines, a chapter still passes):
  - a verse whose English is much shorter or longer than the German
    (word ratio outside 0.75-1.6). Look for a dropped or added clause.
  Hide them with --quiet.

Other forms:
  py check.py --book Romans           whole book
  py check.py --all                   everything (untranslated chapters fail as missing)


4. CONSISTENCY: concord.py
--------------------------
Before settling a word, see how it has been rendered so far:

  py concord.py verkler               every verkleret / verkleren ..., German beside English
  py concord.py Gemeine --book Acts
  py concord.py "gerecht (werden|worden)" --regex
  py concord.py --english favor       reverse: where an English word was used

The last line lists every form found, with counts. If one German word has
two renderings, decide one, put it in GLOSSARY.txt (and rules.json if it
can be checked), and fix the earlier chapters.


5. COMPILE
----------
  py compile.py --book Romans
  py compile.py --all
  py compile.py --all --canon-only           66 books, no Apocrypha
  py compile.py --all --no-notes             reading edition, no NOTE/XREF
  py compile.py --all --format txt,md        default is txt,md,docx

Only chapters that pass check.py are compiled. Others appear as
"[Chapter N not yet translated]" or "[Chapter N not yet checked]", and
compile.py lists what it left out. --include-unchecked overrides that.
Reading-edition files end in _reading. Output goes to compiled\books\ and
compiled\Luther_1545_English.* (or _Canon). Open the .docx in Word or
LibreOffice; export a PDF from there.


6. TESTS
--------
  py -m unittest discover tests

The tests write only into a temporary folder and never touch output\,
compiled\, or logs\.


7. THE GERMAN SOURCE
--------------------
Public-domain Zefania XML "Luther 1545 (Letzte Hand)" (LUT.1545.LH,
2012-08-14), also issued by CrossWire as GerLut1545lh. Luther's own
Early New High German spelling, not the modernized "Bolsinger" text.
Romans 3:28 reads "alleine durch den Glauben". 1 John 5:7-8 has no
Comma Johanneum. 76 books (66 plus 10 Apocrypha), 1,338 chapters,
35,764 verses. Full detail in SOURCE_AND_LICENSE.txt.

THE 1545 PRINT OUTRANKS THE XML. The electronic text has slips. When a
line looks wrong, check the scan of the 1545 Wittenberg print (Hans Lufft):
  https://archive.org/details/bibliagermanica10000vari
  page image: https://archive.org/download/bibliagermanica10000vari/page/n{N}_w1800.jpg
  cross-check: https://archive.org/details/1545-biblia-wittenberg
If the print differs, add an entry with the page as evidence to
source\_original\print_corrections.json and run py prepare_source.py.
The correction then survives every rebuild. If the print itself has the
odd form, keep it as printed (1 Corinthians 15:3 "Christs").
Corrected so far: see source\_original\print_corrections.json for the
full list of 1545 scan-verified corrections (including the original NT
fixes in Romans, 1–2 Corinthians, Philippians, Colossians, 1–2 Peter,
and 1 John, plus Genesis, Job, Isaiah, Ezekiel, Amos, and Luke fixes
verified against bibliagermanica10000vari). The facsimile follows
Luther's book order, so its pages do not follow books.json.
Never correct the German toward an English Bible or a later edition.

Verse numbers are the German numbers. Never renumber to match another
Bible. Rebuild source\ from the XML only if needed: py prepare_source.py
(it does not touch output\ or compiled\).


8. OTHER WAYS TO WORK
---------------------
MANUAL_WORKFLOW.txt   pasting chapters into a chat tool by hand
API_NOTES.txt         translate.py with the paid xAI API: key, dry run,
                      cost estimates, model choice

Whatever produces the English, the same law and the same check.py apply.
