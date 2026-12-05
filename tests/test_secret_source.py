"""Source text must not match the secret scanner.

b97ed55 moved fake keys into tests/secret_fixtures.py so the pieces in the
file are not themselves secrets. This check fails when a later edit puts a
matching literal back, including inside a name.
"""

from __future__ import annotations

import os
import unicodedata
import unittest
from pathlib import Path

from waybook.board import _SECRET_RULES

ROOT = Path(__file__).resolve().parents[1]
_SKIP_DIRS = {".git", "__pycache__"}


def secret_source_hits(root: Path) -> list[str]:
    """Lines whose text matches a write-time secret rule.

    Invisible formatting characters are removed first, the same way a write is
    scanned, so a marker buried in a literal still counts.
    """
    hits: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in _SKIP_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            cleaned = "".join(char for char in text if unicodedata.category(char) != "Cf")
            for rule, pattern in _SECRET_RULES:
                for match in pattern.finditer(cleaned):
                    line = cleaned.count("\n", 0, match.start()) + 1
                    rel = path.relative_to(root).as_posix()
                    hits.append(f"{rel}:{line}: {rule}")
    return hits


class SecretSourceTests(unittest.TestCase):
    def test_source_text_does_not_match_secret_rules(self):
        hits = secret_source_hits(ROOT)
        self.assertEqual(
            hits,
            [],
            "secret scanner matches source text.\n"
            "Fix: assemble the value at runtime from pieces that do not themselves "
            "match, as tests/secret_fixtures.py does.\n" + "\n".join(hits),
        )


if __name__ == "__main__":
    unittest.main()
