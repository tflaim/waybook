"""Stored bodies discard trailing newlines and preserve internal blank lines."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from test_acceptance import init, run


class BodyTrailingNewlinesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _add_body(self, name, body, expected):
        project = self.root / name
        project.mkdir()
        init(project)
        source = project / "body.txt"
        source.write_bytes(body)
        added = run(["add", "decisions", "--title", "Body sample", "--one-liner", "Preserve paragraphs", "--body-file", str(source)], project)
        self.assertEqual((added.returncode, added.stderr), (0, ""))
        self.assertRegex(added.stdout, r"^added dec-\d{8}-[0-9a-f]{6}\n$")
        entry_id = added.stdout.strip().split()[-1]
        shown = run(["--json", "show", entry_id], project)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertEqual(json.loads(shown.stdout)["body"], expected)
        files = list((project / ".waybook" / "board" / "decisions").glob("*.md"))
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].read_text().split("\n---\n", 1)[1], expected + "\n" if expected else "")
        verified = run(["verify"], project)
        self.assertEqual((verified.returncode, verified.stdout, verified.stderr), (0, "ok\n", ""))
        return entry_id

    def test_lf_trailing_newlines_zero_through_five(self):
        ids = []
        for count in range(6):
            with self.subTest(trailing_newlines=count):
                ids.append(self._add_body(f"lf-{count}", b"first\n\nsecond" + b"\n" * count, "first\n\nsecond"))
        self.assertEqual(len(set(ids)), 1)

    def test_crlf_trailing_newlines_zero_through_five(self):
        ids = []
        for count in range(6):
            with self.subTest(trailing_newlines=count):
                ids.append(self._add_body(f"crlf-{count}", b"first\r\n\r\nsecond" + b"\r\n" * count, "first\n\nsecond"))
        self.assertEqual(len(set(ids)), 1)

    def test_newline_only_body_is_empty(self):
        for count in range(6):
            with self.subTest(trailing_newlines=count):
                self._add_body(f"empty-{count}", b"\n" * count, "")

    def test_flush_five_trailing_newlines_preserves_body(self):
        project = self.root / "flush"
        project.mkdir()
        init(project)
        pending = project / ".waybook" / ".pending" / "notes.txt"
        pending.write_bytes(b"first\n\nsecond\n\n\n\n\n")
        flushed = run(["--agent", "tester", "flush"], project)
        self.assertEqual((flushed.returncode, flushed.stdout, flushed.stderr), (0, "", ""))
        self.assertFalse(pending.exists())
        listed = run(["--json", "list", "--section", "open-threads"], project)
        self.assertEqual((listed.returncode, listed.stderr), (0, ""))
        (entry,) = json.loads(listed.stdout)["entries"]
        self.assertEqual(entry["title"], "Unfinished: tester")
        shown = run(["--json", "show", entry["id"]], project)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertEqual(json.loads(shown.stdout)["body"], "first\n\nsecond")
        path = next((project / ".waybook" / "board" / "open-threads").glob("*.md"))
        self.assertEqual(path.read_text().split("\n---\n", 1)[1], "first\n\nsecond\n")
        verified = run(["verify"], project)
        self.assertEqual((verified.returncode, verified.stdout, verified.stderr), (0, "ok\n", ""))


if __name__ == "__main__":
    unittest.main()
