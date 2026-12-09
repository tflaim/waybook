"""Initialization refuses linked destinations before changing any files."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path

from test_acceptance import run


class InitSymlinkTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _snapshot(self):
        found = {}
        for directory, names, files in os.walk(self.root, followlinks=False):
            for name in sorted(names + files):
                path = Path(directory) / name
                info = path.lstat()
                kind = stat.S_IFMT(info.st_mode)
                content = os.readlink(path) if path.is_symlink() else path.read_bytes() if path.is_file() else None
                found[path.relative_to(self.root).as_posix()] = (kind, info.st_mode, info.st_mtime_ns, content)
        return found

    def test_file_symlinks_refuse_without_writes(self):
        for relative in ("README.md", "MIGRATIONS.md", "index.md", "log/writes.jsonl", "log/audit.jsonl", ".pending/.keep"):
            with self.subTest(destination=relative):
                project = self.root / relative.replace("/", "-")
                project.mkdir()
                for directory in ("board/decisions", "board/failed-attempts", "board/open-threads", "archive", "log", ".pending"):
                    (project / ".waybook" / directory).mkdir(parents=True, exist_ok=True)
                destination = project / ".waybook" / relative
                target = self.root / (project.name + "-outside.txt")
                target.write_bytes(b"KEEP\n")
                destination.symlink_to(target)
                before = self._snapshot()
                result = run(["init", "--project-id", "demo"], project)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (9, "", "Cross-project read requires the coordinator role\n"))
                self.assertEqual(self._snapshot(), before)
                self.assertEqual(target.read_bytes(), b"KEEP\n")
                self.assertTrue(destination.is_symlink())
                self.assertFalse((project / ".waybook" / "config.toml").exists())

    def test_directory_symlinks_refuse_without_writes(self):
        for relative in ("log", "board", "board/decisions", "archive", ".pending"):
            with self.subTest(destination=relative):
                project = self.root / relative.replace("/", "-")
                project.mkdir()
                destination = project / ".waybook" / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                target = self.root / (project.name + "-outside")
                target.mkdir()
                destination.symlink_to(target, target_is_directory=True)
                before = self._snapshot()
                result = run(["init", "--project-id", "demo"], project)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (9, "", "Cross-project read requires the coordinator role\n"))
                self.assertEqual(self._snapshot(), before)
                self.assertEqual(list(target.iterdir()), [])
                self.assertTrue(destination.is_symlink())
                self.assertFalse((project / ".waybook" / "config.toml").exists())

    def test_waybook_symlink_refuses_without_writes(self):
        project = self.root / "proj"
        project.mkdir()
        target = self.root / "outside"
        target.mkdir()
        (project / ".waybook").symlink_to(target, target_is_directory=True)
        before = self._snapshot()
        result = run(["init", "--project-id", "demo"], project)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (9, "", "Cross-project read requires the coordinator role\n"))
        self.assertEqual(self._snapshot(), before)
        self.assertEqual(list(target.iterdir()), [])
        self.assertTrue((project / ".waybook").is_symlink())
        self.assertFalse((project / ".waybook" / "config.toml").exists())

    def test_stale_regular_readme_can_be_replaced(self):
        project = self.root / "proj"
        (project / ".waybook").mkdir(parents=True)
        readme = project / ".waybook" / "README.md"
        readme.write_text("stale README\n")
        result = run(["init", "--project-id", "demo"], project)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, f"initialized {project.resolve()}\n", ""))
        self.assertTrue(readme.is_file())
        self.assertFalse(readme.is_symlink())
        self.assertTrue(readme.read_bytes().startswith(b"# Waybook board"))
        self.assertNotIn(b"stale README", readme.read_bytes())
        verified = run(["verify"], project)
        self.assertEqual((verified.returncode, verified.stdout, verified.stderr), (0, "ok\n", ""))

    def test_fresh_init_has_exact_file_tree(self):
        project = self.root / "proj"
        project.mkdir()
        result = run(["init", "--project-id", "demo"], project)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, f"initialized {project.resolve()}\n", ""))
        base = project / ".waybook"
        self.assertEqual({path.relative_to(base).as_posix() for path in base.rglob("*")}, {
            ".heartbeat", ".pending", ".pending/.keep", "MIGRATIONS.md", "README.md", "archive", "board", "board/decisions", "board/failed-attempts", "board/open-threads", "config.toml", "index.md", "log", "log/audit.jsonl", "log/writes.jsonl",
        })
        self.assertEqual((base / ".pending/.keep").read_bytes(), b"")
        self.assertEqual((base / "log/writes.jsonl").read_bytes(), b"")
        self.assertEqual((base / "log/audit.jsonl").read_bytes(), b"")
        self.assertEqual((base / "index.md").read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
