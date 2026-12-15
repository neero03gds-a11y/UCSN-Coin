"""Report documentation changes since the baselines in SOURCES.md. Read only."""
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCES = Path(__file__).with_name("SOURCES.md")
REPO = "https://github.com/neero03gds-a11y/UCSN-Coin"
BRANCHES = {"main", "research/t05-integrated-scheduling",
            "sim-013/daily-simulator-v0", "research/ucsn-system-lab"}
ROW = re.compile(
    r"^\| \[([^]]+)\]\(" + re.escape(REPO) + r"/tree/\1\) \| "
    r"\[([a-f0-9]{8})\]\(" + re.escape(REPO) + r"/tree/([a-f0-9]{40})\) \|",
    re.MULTILINE,
)
EXTENSIONS = (".md", ".mdx", ".markdown", ".html", ".htm", ".txt",
              ".rst", ".adoc", ".pdf", ".docx", ".odt")


def baselines(markdown):
    pins = {}
    for branch, short, revision in ROW.findall(markdown):
        if branch in pins or not revision.startswith(short):
            raise ValueError(f"Duplicate or inconsistent baseline for {branch}")
        pins[branch] = revision
    if pins.keys() != BRANCHES:
        raise ValueError(f"Check SOURCES.md rows for {sorted(BRANCHES ^ pins.keys())}")
    return pins


def documents(ref, root):
    data = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--full-tree", ref + "^{commit}"], cwd=root, stderr=subprocess.PIPE
    )
    docs = {}
    for entry in data.split(b"\0"):
        if entry:
            info, path = entry.split(b"\t", 1)
            name = path.decode("utf-8", "surrogateescape")
            if name.lower().endswith(EXTENSIONS) or name.startswith(("docs/", "decisions/")):
                docs[name] = info
    return docs


def compare(branch, base, root=ROOT):
    before = documents(base, root)
    after = documents("refs/remotes/origin/" + branch, root)
    changes = {}
    for path in sorted(before.keys() | after.keys()):
        if before.get(path) != after.get(path):
            changes[path] = "A" if path not in before else "D" if path not in after else "M"
    return len(after), changes


def main():
    for branch, base in baselines(SOURCES.read_text(encoding="utf-8")).items():
        count, changes = compare(branch, base)
        message = f"{branch} vs {base[:8]} — {count} documents, {len(changes)} changes"
        print(message)
        if changes:
            if os.environ.get("GITHUB_ACTIONS") == "true":
                print(f"::warning file=docs/prototype/SOURCES.md::{message}")
            print(f"{REPO}/compare/{base}..{branch}")
            for name, status in changes.items():
                print(f"  {status} {ascii(name)}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Source check incomplete. Check SOURCES.md and fetch origin. {error}")
