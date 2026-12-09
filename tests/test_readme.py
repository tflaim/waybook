"""The documented test command has to be one this repo can run.

The development section has said to run pytest since the first public
commit. pytest is not a dependency. The suite is the standard-library
unittest runner.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
COMMAND = "python3 -m unittest discover -s tests"


def development_command(readme: str) -> str:
    marker = "## Development and testing"
    start = readme.index(marker)
    rest = readme[start:]
    nxt = rest.find("\n## ", 1)
    section = rest if nxt < 0 else rest[:nxt]
    fenced = re.findall(r"```sh\n(.*?)```", section, re.DOTALL)
    if len(fenced) != 1:
        raise AssertionError(f"expected one shell fence, found {len(fenced)}")
    return fenced[0].strip()


class ReadmeTests(unittest.TestCase):
    def test_development_command_is_stdlib_unittest(self):
        command = development_command(README.read_text(encoding="utf-8"))
        self.assertEqual(
            command,
            COMMAND,
            "README tells people to run a test command this repo does not provide.\n"
            f"Fix: document `{COMMAND}`.",
        )
        self.assertNotIn("pytest", command)


if __name__ == "__main__":
    unittest.main()
