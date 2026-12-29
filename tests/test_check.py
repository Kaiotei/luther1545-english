#!/usr/bin/env python3
"""Tests for check.py. No API key is required."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

import check as check_mod  # noqa: E402
import kit_common as kit  # noqa: E402
import translate as translate_mod  # noqa: E402


SOURCE = """\
# Luther 1545 (Letzte Hand) — Sample 1

1:1 AM anfang schuff Gott Himel vnd Erden.
NOTE: Wind ist da zumal noch nicht gewest.
XREF: Joh. 1.; Col. 1.; Ebre. 11.; Psal. 33.
1:2 So halten wir es nu / alleine durch den Glauben.
"""

GOOD = """\
# Luther 1545 English — Sample 1

1:1 In the beginning God created the heaven and the earth.
NOTE: Wind was not there yet at that time.
XREF: Joh. 1.; Col. 1.; Ebre. 11.; Psal. 33.
1:2 So we hold now, through faith alone.
"""


class CheckTextTests(unittest.TestCase):
    def test_copied_xref_passes(self) -> None:
        self.assertEqual(check_mod.check_texts(SOURCE, GOOD), [])

    def test_omitted_verse_fails(self) -> None:
        output = "\n".join(line for line in GOOD.splitlines() if not line.startswith("1:2"))
        reasons = check_mod.check_texts(SOURCE, output)
        self.assertTrue(any("missing verse 1:2" in reason for reason in reasons))

    def test_translated_xref_fails(self) -> None:
        output = GOOD.replace("XREF: Joh. 1.; Col. 1.; Ebre. 11.; Psal. 33.", "XREF: John 1; Colossians 1.")
        reasons = check_mod.check_texts(SOURCE, output)
        self.assertTrue(any("XREF mismatch" in reason for reason in reasons))

    def test_split_allein_requires_alone(self) -> None:
        source = "1:1 bleibet al lein lauter Gottes gnade.\n"
        output = "1:1 there remains the pure grace of God.\n"
        reasons = check_mod.check_texts(source, output)
        self.assertTrue(any("alone" in reason for reason in reasons))

    def test_untranslated_verse_fails(self) -> None:
        source = "1:1 AM anfang schuff Gott Himel vnd Erden.\n"
        output = "1:1 AM anfang schuff Gott Himel vnd Erden.\n"
        reasons = check_mod.check_texts(source, output)
        self.assertTrue(any("identical to the German" in reason for reason in reasons))

    def test_dropped_alone_fails(self) -> None:
        output = GOOD.replace("through faith alone.", "through faith.")
        reasons = check_mod.check_texts(SOURCE, output)
        self.assertTrue(any("alone" in reason for reason in reasons))

    def test_preamble_fails(self) -> None:
        output = "Here is the translation:\n" + GOOD
        reasons = check_mod.check_texts(SOURCE, output)
        self.assertTrue(any("preamble" in reason for reason in reasons))

    def test_mock_translation_fails(self) -> None:
        book = kit.resolve_book("Romans")
        source = kit.source_chapter_path(book, 3).read_text(encoding="utf-8")
        output = translate_mod.mock_translation(source, book, 3, "mock", "modern")
        reasons = check_mod.check_texts(source, output)
        self.assertTrue(reasons)
        self.assertTrue(any("alone" in reason for reason in reasons))

    def test_archaic_word_fails(self) -> None:
        output = GOOD.replace("In the beginning", "In the beginning thou")
        reasons = check_mod.check_texts(SOURCE, output)
        self.assertTrue(any("archaic word thou" in reason for reason in reasons))

    # --- wording checks (USER_LAW) ---

    def test_herr_requires_lord(self) -> None:
        source = "1:1 Vnd der HERR sprach zu Mose.\n"
        self.assertEqual(check_mod.check_texts(source, "1:1 And the LORD spoke to Mose.\n"), [])
        reasons = check_mod.check_texts(source, "1:1 And the Lord spoke to Mose.\n")
        self.assertTrue(any("no LORD" in r for r in reasons))

    def test_herr_mixed_case_forms(self) -> None:
        source = "1:1 Abraham bleib stehen fur dem HERrn.\n"
        self.assertEqual(check_mod.check_texts(source, "1:1 Abraham remained standing before the LORD.\n"), [])

    def test_lord_without_herr_fails(self) -> None:
        source = "1:1 Vnd Jhesus sprach / HErr / hilff mir.\n"
        self.assertEqual(check_mod.check_texts(source, "1:1 And Jhesus said, Lord, help me.\n"), [])
        reasons = check_mod.check_texts(source, "1:1 And Jhesus said, LORD, help me.\n")
        self.assertTrue(any("source has no HERR" in r for r in reasons))

    def test_german_residue_fails(self) -> None:
        source = "1:1 Vnd sie giengen hin vnd sahen es.\n"
        reasons = check_mod.check_texts(source, "1:1 And they went there vnd saw it.\n")
        self.assertTrue(any("German left in English: vnd" in r for r in reasons))

    def test_printed_names_are_not_residue(self) -> None:
        source = "1:1 Da sprach Jhesus zu Petro.\n"
        self.assertEqual(check_mod.check_texts(source, "1:1 Then Jhesus said to Petro.\n"), [])

    def test_english_name_form_fails(self) -> None:
        source = "1:1 Da sprach Jhesus zu jnen.\n"
        reasons = check_mod.check_texts(source, "1:1 Then Jesus said to them.\n")
        self.assertTrue(any("names-as-printed" in r for r in reasons))

    def test_penance_fails(self) -> None:
        source = "1:1 Thut Busse / denn das Himelreich ist nahe.\n"
        self.assertEqual(check_mod.check_texts(source, "1:1 Repent, for the kingdom of heaven is near.\n"), [])
        reasons = check_mod.check_texts(source, "1:1 Do penance, for the kingdom of heaven is near.\n")
        self.assertTrue(any("busse-not-penance" in r for r in reasons))

    def test_justified_needs_rechtfertigen(self) -> None:
        source = "1:1 Das der Mensch gerecht werde durch den glauben.\n"
        reasons = check_mod.check_texts(source, "1:1 That man be justified through faith.\n")
        self.assertTrue(any("justify-only-for-rechtfertigen" in r for r in reasons))
        source = "1:1 Der ist gerechtfertiget von der sunden.\n"
        self.assertEqual(check_mod.check_texts(source, "1:1 He is justified from sins.\n"), [])

    def test_church_needs_kirche(self) -> None:
        source = "1:1 Grüsset die Gemeine in jrem Hause.\n"
        reasons = check_mod.check_texts(source, "1:1 Greet the church in their house.\n")
        self.assertTrue(any("church-only-for-kirche" in r for r in reasons))

    def test_gnade_favor_allowed_for_hulde(self) -> None:
        source = "1:1 Vnd neiget sein Hulde zu jm / vnd lies jn gnade finden.\n"
        output = "1:1 And inclined his favor to him, and let him find grace.\n"
        self.assertEqual(check_mod.check_texts(source, output), [])
        source = "1:1 Vnd lies jn gnade finden.\n"
        reasons = check_mod.check_texts(source, "1:1 And let him find favor.\n")
        self.assertTrue(any("gnade-not-favor" in r for r in reasons))

    def test_heiland_requires_savior(self) -> None:
        source = "1:1 Denn euch ist heute der Heiland geborn.\n"
        reasons = check_mod.check_texts(source, "1:1 For to you today the deliverer is born.\n")
        self.assertTrue(any("heiland-savior" in r for r in reasons))

    def test_ratio_warning_does_not_fail(self) -> None:
        source = "1:1 Vnd er gieng hin vnd kam gen Jerusalem vnd leret im Tempel alle tage.\n"
        output = "1:1 And he went.\n"
        self.assertEqual(check_mod.check_texts(source, output), [])
        warnings = check_mod.check_warnings(source, output)
        self.assertTrue(any("word ratio" in w for w in warnings))
        full = "1:1 And he went there and came to Jerusalem and taught in the temple all days.\n"
        self.assertEqual(check_mod.check_warnings(source, full), [])

    def test_next_returns_failing_chapter_before_a_later_gap(self) -> None:
        books = [
            {"folder": "01_Genesis", "chapter_numbers": [1, 2]},
            {"folder": "02_Exodus", "chapter_numbers": [1]},
        ]

        def reasons_for(book: dict, chapter: int) -> list[str]:
            if book["folder"] == "01_Genesis" and chapter == 1:
                return ["output/01_Genesis/ch001.txt: XREF mismatch"]
            if book["folder"] == "01_Genesis" and chapter == 2:
                return ["output/01_Genesis/ch002.txt: missing"]
            return []

        found = check_mod.first_incomplete(books, reasons_for)
        self.assertIsNotNone(found)
        assert found is not None
        book, chapter, reasons = found
        self.assertEqual(book["folder"], "01_Genesis")
        self.assertEqual(chapter, 1)
        self.assertIn("XREF mismatch", reasons[0])

    def test_work_order_finishes_genesis_then_nt_then_ot(self) -> None:
        books = [
            {"folder": "01_Genesis", "section": "Old Testament", "chapter_numbers": [50]},
            {"folder": "02_Exodus", "section": "Old Testament", "chapter_numbers": [1]},
            {"folder": "40_Matthew", "section": "New Testament", "chapter_numbers": [1]},
            {"folder": "67_Tobit", "section": "Apocrypha", "chapter_numbers": [1]},
        ]
        folders = [book["folder"] for book, _chapter in check_mod.iter_jobs(books)]
        self.assertEqual(
            folders,
            ["01_Genesis", "40_Matthew", "02_Exodus", "67_Tobit"],
        )


def main() -> int:
    kit.configure_stdio()
    print(f"Running check tests from {KIT_ROOT}")
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
