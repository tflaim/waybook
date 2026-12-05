"""waybook sources must not silence a type checker.

Parsed frontmatter belongs on Entry. An unread dynamic attribute does not.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def type_ignore_hits(root: Path) -> list[str]:
    hits: list[str] = []
    for path in sorted((root / "waybook").glob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "type: ignore" in line:
                hits.append(f"{path.relative_to(root).as_posix()}:{number}")
    return hits


class TypeIgnoreTests(unittest.TestCase):
    def test_waybook_sources_have_no_type_ignore(self):
        hits = type_ignore_hits(ROOT)
        self.assertEqual(
            hits,
            [],
            "A type: ignore is hiding a missing field.\n"
            "Fix: declare the field on the dataclass.\n" + "\n".join(hits),
        )


if __name__ == "__main__":
    unittest.main()
