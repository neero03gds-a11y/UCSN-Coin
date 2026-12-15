"""Exercise the documentation check against disposable Git history."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from check_sources import BRANCHES, SOURCES, baselines, compare


class SourceCheck(unittest.TestCase):
    def test_baselines(self):
        data = SOURCES.read_text(encoding="utf-8")
        self.assertEqual(set(baselines(data)), BRANCHES)
        for invalid in ("", data + data, data.replace("[main]", "[missing]")):
            with self.assertRaises(ValueError):
                baselines(invalid)

    def test_remote_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.check_output(
                    ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                     *args], cwd=root, stderr=subprocess.PIPE, text=True
                ).strip()

            git("init", "-q")
            (root / "note.md").write_text("first")
            (root / "old.html").touch()
            git("add", ".")
            git("commit", "-qm", "base")
            base = git("rev-parse", "HEAD")
            ref = "refs/remotes/origin/research/example"
            git("update-ref", ref, base)
            self.assertEqual(compare("research/example", base, root), (2, {}))
            (root / "note.md").write_text("second")
            (root / "old.html").unlink()
            (root / "new file.MD").touch()
            (root / "engine.py").touch()
            git("add", "-A")
            git("commit", "-qm", "change")
            git("update-ref", ref, "HEAD")
            self.assertEqual(compare("research/example", base, root),
                             (2, {"note.md": "M", "old.html": "D", "new file.MD": "A"}))
            with self.assertRaises(subprocess.CalledProcessError):
                compare("missing", base, root)
            with self.assertRaises(subprocess.CalledProcessError):
                compare("research/example", "0" * 40, root)


if __name__ == "__main__":
    unittest.main()
