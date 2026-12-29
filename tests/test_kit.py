#!/usr/bin/env python3
"""Self-test for the Luther 1545 translation kit.

No API key is required. Run from the kit root:

    py tests/test_kit.py

or:

    python tests/test_kit.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

# Allow running from the kit root or from tests/.
KIT_ROOT = Path(__file__).resolve().parent.parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

import compile as compile_mod  # noqa: E402
import kit_common as kit  # noqa: E402
import translate as translate_mod  # noqa: E402


class SourceVerificationTests(unittest.TestCase):
    def test_counts(self) -> None:
        data = json.loads((KIT_ROOT / "books.json").read_text(encoding="utf-8"))
        totals = data["totals"]
        self.assertEqual(totals["books"], 76)
        self.assertEqual(totals["chapters"], 1338)
        self.assertEqual(totals["verses"], 35764)
        self.assertGreater(totals["verse_words"], 800_000)
        self.assertEqual(len(list((KIT_ROOT / "source").glob("*/ch*.txt"))), 1338)

    def test_genesis_1_john_1_romans_328(self) -> None:
        gen = (KIT_ROOT / "source" / "01_Genesis" / "ch001.txt").read_text(encoding="utf-8")
        self.assertIn("1:1 AM anfang schuff Gott Himel vnd Erden.", gen)
        self.assertIn("der Geist Gottes schwebet auff dem Wasser.", gen)
        joh = (KIT_ROOT / "source" / "43_John" / "ch001.txt").read_text(encoding="utf-8")
        self.assertIn("1:1 JM anfang war das Wort", joh)
        rom = (KIT_ROOT / "source" / "45_Romans" / "ch003.txt").read_text(encoding="utf-8")
        self.assertIn("alleine durch den Glauben", rom)
        self.assertIn("3:28 ", rom)

    def test_no_comma_johanneum(self) -> None:
        text = (KIT_ROOT / "source" / "62_1_John" / "ch005.txt").read_text(encoding="utf-8")
        self.assertIn("drey sind die da zeugen auff Erden", text)
        self.assertNotIn("Vater, das Wort", text)
        self.assertNotIn("Vater das Wort", text)

    def test_resolve_book(self) -> None:
        books = kit.load_books()
        self.assertEqual(kit.resolve_book("Genesis", books)["folder"], "01_Genesis")
        self.assertEqual(kit.resolve_book("Röm", books)["folder"], "45_Romans")
        self.assertEqual(kit.resolve_book("John", books)["folder"], "43_John")
        self.assertEqual(kit.resolve_book("1 John", books)["folder"], "62_1_John")
        self.assertEqual(kit.resolve_book("45", books)["folder"], "45_Romans")


class ScriptTests(unittest.TestCase):
    """Write only into a temporary folder, never into the real output/,
    compiled/ or logs/ (a real Obadiah or Philemon translation must survive
    a test run)."""

    def setUp(self) -> None:
        import tempfile

        # Inside the kit folder, because translate.py prints paths relative to it.
        self._tmp = tempfile.TemporaryDirectory(prefix=".tmp_test_", dir=KIT_ROOT / "tests")
        tmp = Path(self._tmp.name)
        patches = [
            mock.patch.object(kit, "OUTPUT_DIR", tmp / "output"),
            mock.patch.object(kit, "COMPILED_DIR", tmp / "compiled"),
            mock.patch.object(kit, "LOG_DIR", tmp / "logs"),
            mock.patch.object(translate_mod, "USAGE_LOG", tmp / "logs" / "usage.jsonl"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self._tmp.cleanup)

    def test_dry_run_genesis_1(self) -> None:
        rc = translate_mod.main(["--book", "Genesis", "--range", "1", "--dry-run"])
        self.assertEqual(rc, 0)

    def test_dry_run_does_not_write_or_need_key(self) -> None:
        dest = kit.output_chapter_path(kit.resolve_book("Obadiah"), 1)
        if dest.exists():
            dest.unlink()
        with mock.patch.dict("os.environ", {"XAI_API_KEY": ""}, clear=False):
            rc = translate_mod.main(["--book", "Obadiah", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertFalse(dest.exists())

    def test_mock_and_compile(self) -> None:
        book = kit.resolve_book("Obadiah")
        dest = kit.output_chapter_path(book, 1)
        compiled_txt = kit.COMPILED_DIR / "books" / f"{book['folder']}.txt"
        compiled_md = kit.COMPILED_DIR / "books" / f"{book['folder']}.md"
        compiled_docx = kit.COMPILED_DIR / "books" / f"{book['folder']}.docx"
        for path in (dest, compiled_txt, compiled_md, compiled_docx):
            if path.exists():
                path.unlink()
        rc = translate_mod.main(["--book", "Obadiah", "--mock"])
        self.assertEqual(rc, 0)
        self.assertTrue(dest.is_file())
        text = dest.read_text(encoding="utf-8")
        self.assertIn("1:1", text)
        self.assertIn("MOCK", text)
        # A mock chapter fails check.py, so by default it is left out.
        rc = compile_mod.main(["--book", "Obadiah", "--format", "txt"])
        self.assertEqual(rc, 1)
        rc = compile_mod.main(["--book", "Obadiah", "--format", "txt,md,docx", "--include-unchecked"])
        self.assertEqual(rc, 0)
        self.assertTrue(compiled_txt.is_file())
        self.assertTrue(compiled_md.is_file())
        self.assertTrue(compiled_docx.is_file())
        self.assertIn("Obadiah 1", compiled_txt.read_text(encoding="utf-8"))
        # docx is a zip with a word/document.xml part
        import zipfile

        with zipfile.ZipFile(compiled_docx) as zf:
            self.assertIn("word/document.xml", zf.namelist())
            xml = zf.read("word/document.xml").decode("utf-8")
            self.assertIn("Obadiah", xml)

    def test_compile_no_notes_reading_edition(self) -> None:
        book = kit.resolve_book("Obadiah")
        dest = kit.output_chapter_path(book, 1)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text("1:1 A verse.\nNOTE: A note.\nXREF: Gen. 1.\n", encoding="utf-8")
        rc = compile_mod.main(["--book", "Obadiah", "--format", "txt", "--include-unchecked", "--no-notes"])
        self.assertEqual(rc, 0)
        text = (kit.COMPILED_DIR / "books" / f"{book['folder']}_reading.txt").read_text(encoding="utf-8")
        self.assertIn("1:1 A verse.", text)
        self.assertNotIn("NOTE:", text)
        self.assertNotIn("XREF:", text)

    def test_missing_key_aborts_real_run(self) -> None:
        env = {k: v for k, v in __import__("os").environ.items() if k not in {"XAI_API_KEY", "X_AI_API_KEY"}}
        with mock.patch.dict("os.environ", env, clear=True):
            rc = translate_mod.main(["--book", "Obadiah", "--range", "1", "--force"])
        self.assertEqual(rc, 2)

    def test_mocked_api_call(self) -> None:
        book = kit.resolve_book("Philemon")
        dest = kit.output_chapter_path(book, 1)
        if dest.exists():
            dest.unlink()
        fake_response = {
            "choices": [
                {
                    "message": {
                        "content": "# Luther 1545 English — Philemon 1\n\n1:1 MOCKAPI Paul, a prisoner of Christ Jesus.\n"
                    }
                }
            ],
            "usage": {
                "prompt_tokens": 1000,
                "completion_tokens": 80,
                "total_tokens": 1080,
                "prompt_tokens_details": {"cached_tokens": 800},
            },
        }

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(fake_response).encode("utf-8")

        with mock.patch.dict("os.environ", {"XAI_API_KEY": "test-key-not-real"}):
            with mock.patch("urllib.request.urlopen", return_value=FakeResp()) as opener:
                rc = translate_mod.main(["--book", "Philemon", "--range", "1", "--force"])
        self.assertEqual(rc, 0)
        self.assertTrue(opener.called)
        text = dest.read_text(encoding="utf-8")
        self.assertIn("1:1 MOCKAPI Paul", text)
        # cleanup test artifacts so a fresh kit does not look partly translated
        dest.unlink()


def main() -> int:
    kit.configure_stdio()
    print(f"Running kit tests from {KIT_ROOT}")
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
