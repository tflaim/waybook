"""The MCP server must not grow a second boolean parser.

Before 3625fd6, bool() on a tool argument treated the string "false" as true,
so archived and dry_run did the opposite of what the caller said. Parsing
lives in waybook.operations.parse_bool.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP = ROOT / "waybook" / "mcp_server.py"


def boolean_parser_violations(source: str) -> list[str]:
    violations: list[str] = []
    if "def parse_read_only" in source:
        violations.append(
            "parse_read_only is a second boolean parser. "
            "Fix: call waybook.operations.parse_bool. "
            'bool() treats the string "false" as true.'
        )
    if "bool(args" in source or "bool(arguments" in source:
        violations.append(
            'bool() on a tool argument treats the string "false" as true. '
            "Fix: call waybook.operations.parse_bool."
        )
    return violations


class OneBooleanParserTests(unittest.TestCase):
    def test_mcp_server_has_one_boolean_parser(self):
        violations = boolean_parser_violations(MCP.read_text(encoding="utf-8"))
        self.assertEqual(violations, [], "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
