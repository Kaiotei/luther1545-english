#!/usr/bin/env python3
"""Unit tests for the read-only Luther 1545 accuracy audit pipeline."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
KIT_ROOT = SCRIPTS_DIR.parents[3]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

import audit_pipeline as ap  # noqa: E402
import kit_common as kit  # noqa: E402


class AuditPipelineTests(unittest.TestCase):
    def test_snapshot_and_verify_readonly_detects_no_change_and_tamper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            snap_file = tmp_path / "snap.json"

            # Create an isolated temporary mini-kit root and point KIT_ROOT there
            fake_root = tmp_path / "fake_kit"
            (fake_root / "source" / "01_Genesis").mkdir(parents=True)
            (fake_root / "output" / "01_Genesis").mkdir(parents=True)
            (fake_root / "source" / "_original").mkdir(parents=True)
            (fake_root / "compiled" / "books").mkdir(parents=True)
            (fake_root / "logs").mkdir(parents=True)

            src_ch = fake_root / "source" / "01_Genesis" / "ch001.txt"
            out_ch = fake_root / "output" / "01_Genesis" / "ch001.txt"
            src_ch.write_text("1:1 AM anfang schuff Gott Himel vnd Erden.\n", encoding="utf-8")
            out_ch.write_text("1:1 In the beginning God created heaven and earth.\n", encoding="utf-8")
            (fake_root / "books.json").write_text(
                (KIT_ROOT / "books.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            orig_root = ap.KIT_ROOT
            orig_kit_root = kit.ROOT
            orig_books_path = kit.BOOKS_PATH
            orig_source_dir = kit.SOURCE_DIR
            orig_output_dir = kit.OUTPUT_DIR
            try:
                ap.KIT_ROOT = fake_root
                kit.ROOT = fake_root
                kit.BOOKS_PATH = fake_root / "books.json"
                kit.SOURCE_DIR = fake_root / "source"
                kit.OUTPUT_DIR = fake_root / "output"

                rc = ap.main(["snapshot", "--book", "Genesis", "--range", "1", "--out", str(snap_file)])
                self.assertEqual(rc, 0)
                self.assertEqual(ap.main(["verify-readonly", "--snapshot", str(snap_file)]), 0)

                # Modify a byte -> must fail
                out_ch.write_text("1:1 In the beginning God created heaven and earth!\n", encoding="utf-8")
                self.assertEqual(ap.main(["verify-readonly", "--snapshot", str(snap_file)]), 1)

                # Restore and add an unexpected file -> must fail
                out_ch.write_text("1:1 In the beginning God created heaven and earth.\n", encoding="utf-8")
                extra = fake_root / "logs" / "stray.txt"
                extra.write_text("oops\n", encoding="utf-8")
                self.assertEqual(ap.main(["verify-readonly", "--snapshot", str(snap_file)]), 1)
            finally:
                ap.KIT_ROOT = orig_root
                kit.ROOT = orig_kit_root
                kit.BOOKS_PATH = orig_books_path
                kit.SOURCE_DIR = orig_source_dir
                kit.OUTPUT_DIR = orig_output_dir

    def test_page_map_genesis_1_to_10(self) -> None:
        books = kit.load_books()
        genesis = kit.resolve_book("Genesis", books)
        pmap = ap.build_book_page_map(genesis)
        pages_1_10 = sorted({p for ch in range(1, 11) for p in pmap[ch]["pages"]})
        self.assertTrue(pages_1_10)
        self.assertEqual(pages_1_10[0], 22)
        self.assertGreaterEqual(pages_1_10[-1], 31)
        self.assertLessEqual(pages_1_10[-1], 33)
        # Ensure chapters with and without direct anchors both resolve pages
        self.assertEqual(pmap[1]["source"], "anchored")
        self.assertTrue(all(pmap[ch]["pages"] for ch in range(1, 11)))

    def test_prescan_catches_known_genesis_findings(self) -> None:
        # Test every heuristic detector against an isolated synthetic mini-kit so fixes
        # applied to live output/ do not break the test suite.
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_root = tmp_path / "fake_kit"
            (fake_root / "source" / "01_Genesis").mkdir(parents=True)
            (fake_root / "output" / "01_Genesis").mkdir(parents=True)
            (fake_root / "source" / "_original").mkdir(parents=True)
            (fake_root / "compiled" / "books").mkdir(parents=True)
            (fake_root / "logs").mkdir(parents=True)
            (fake_root / "books.json").write_text(
                (KIT_ROOT / "books.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            (fake_root / "rules.json").write_text(
                (KIT_ROOT / "rules.json").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            src_ch1 = fake_root / "source" / "01_Genesis" / "ch001.txt"
            out_ch1 = fake_root / "output" / "01_Genesis" / "ch001.txt"
            src_ch1.write_text(
                "\n".join(
                    [
                        "1:11 Es lasse die Erde auffgehen Gras vnd Kraut.",
                        "NOTE: Gras. Kraut.",
                        "1:26 Vnd Mose sprach.",
                        "1:27 Vnd Gott machet den Menschen vnd sprach.",
                        "1:28 Nach diesen Geschichten erwürgeten sie den Syrer.",
                        "NOTE: Vide hoc est sit plus valde enim quod non est.",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            out_ch1.write_text(
                "\n".join(
                    [
                        "1:11 Let the earth bring forth grass and plants.",
                        "NOTE: Grass. Herb.",
                        "1:26 And Moses spoke.",
                        "1:27 And God makes the human and spoke.",
                        "1:28 After these stories they strangled the Syrer.",
                        "NOTE: Vide hoc est sit plus valde enim quod non est.",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            out_json = tmp_path / "prescan.json"
            orig_root = ap.KIT_ROOT
            orig_kit_root = kit.ROOT
            orig_books_path = kit.BOOKS_PATH
            orig_source_dir = kit.SOURCE_DIR
            orig_output_dir = kit.OUTPUT_DIR
            try:
                ap.KIT_ROOT = fake_root
                kit.ROOT = fake_root
                kit.BOOKS_PATH = fake_root / "books.json"
                kit.SOURCE_DIR = fake_root / "source"
                kit.OUTPUT_DIR = fake_root / "output"

                rc = ap.main(["prescan", "--book", "Genesis", "--range", "1", "--json", str(out_json)])
                self.assertEqual(rc, 0)
                data = json.loads(out_json.read_text(encoding="utf-8"))
                by_loc_code = {(f["chapter"], f["verse"], f["code"]) for f in data["flags"]}
                expected = [
                    (1, 11, "VERSE_NOTE_LEXICAL_MISMATCH"),
                    (1, 26, "CONVENTION_DRIFT"),
                    (1, 27, "MIXED_ENHG_PRETERITE"),
                    (1, 28, "ENHG_FALSE_FRIEND"),
                    (1, 28, "UNTRANSLATED_GERMAN_TOKEN"),
                    (1, 28, "LATIN_NOTE"),
                    (1, 28, "XML_SOURCE_SUSPECT"),
                ]
                for item in expected:
                    self.assertIn(item, by_loc_code, f"Missing expected prescan flag {item}")
            finally:
                ap.KIT_ROOT = orig_root
                kit.ROOT = orig_kit_root
                kit.BOOKS_PATH = orig_books_path
                kit.SOURCE_DIR = orig_source_dir
                kit.OUTPUT_DIR = orig_output_dir

            # Live-corpus sanity check: fixed Genesis chapters still pass check.py cleanly
            live_json = tmp_path / "live_prescan.json"
            rc_live = ap.main(["prescan", "--book", "Genesis", "--range", "1,2,22", "--json", str(live_json)])
            self.assertEqual(rc_live, 0)
            live_data = json.loads(live_json.read_text(encoding="utf-8"))
            self.assertEqual(live_data["check_failures"], [])

    def test_validate_fixes_accepts_user_law_fix_and_rejects_violations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            good_fixes = tmp_path / "good.json"
            good_fixes.write_text(
                json.dumps(
                    [
                        {
                            "chapter": 22,
                            "verse": 5,
                            "note": None,
                            "proposed_english": (
                                "And said to his boys, Stay here with the donkey. "
                                "I and the boy will go there. And when we have worshiped, "
                                "we will come back to you."
                            ),
                        }
                    ]
                ),
                encoding="utf-8",
            )
            self.assertEqual(ap.main(["validate-fixes", "--book", "Genesis", "--fixes", str(good_fixes)]), 0)

            bad_fixes = tmp_path / "bad.json"
            bad_fixes.write_text(
                json.dumps(
                    [
                        {
                            "chapter": 2,
                            "verse": 18,
                            "note": None,
                            "proposed_english": (
                                "And God the LORD said, It is not good that thou be by thyself. "
                                "I will make him a helper who will be around him."
                            ),
                        }
                    ]
                ),
                encoding="utf-8",
            )
            self.assertEqual(ap.main(["validate-fixes", "--book", "Genesis", "--fixes", str(bad_fixes)]), 1)


if __name__ == "__main__":
    unittest.main()
