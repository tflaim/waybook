"""Shell in this repo must stay portable to BSD sed.

c2db866 replaced `sed -i` in the hook tests because BSD sed rejects that
form when no backup suffix is given. Two macOS checks failed on it.
"""

from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SHELL_ROOTS = ("githooks", "hooks", ".cursor", "skills", "install.sh")
_SKIP_SUFFIXES = {".md", ".png", ".svg", ".pyc"}
_SED_IN_PLACE = re.compile(r"\bsed\s+-i\b")


def gnu_sed_inplace_hits(root: Path) -> list[str]:
    files: list[Path] = []
    for rel in _SHELL_ROOTS:
        path = root / rel
        if path.is_file():
            files.append(path)
            continue
        if not path.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(path):
            dirnames[:] = sorted(name for name in dirnames if name != "__pycache__")
            for name in sorted(filenames):
                files.append(Path(dirpath) / name)
    hits: list[str] = []
    for path in files:
        if path.suffix in _SKIP_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if _SED_IN_PLACE.search(line):
                hits.append(f"{path.relative_to(root).as_posix()}:{number}")
    return hits


class PortableShellTests(unittest.TestCase):
    def test_shell_does_not_use_gnu_sed_inplace(self):
        hits = gnu_sed_inplace_hits(ROOT)
        self.assertEqual(
            hits,
            [],
            "BSD sed rejects sed -i with no suffix.\n"
            "Fix: write sed's output to a temp file and mv it into place.\n" + "\n".join(hits),
        )


if __name__ == "__main__":
    unittest.main()
