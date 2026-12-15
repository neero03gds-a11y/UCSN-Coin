"""Read the public peer's GitHub trees. No checkout or execution of peer code."""
import html
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

OWNER = "neero03gds-a11y"
PEERS = {
    "UCSN-Coin": ("UCSN-Wallet", {"main"}),
    "UCSN-Wallet": ("UCSN-Coin", {"main", "prototype"}),
}
PINS = Path(__file__).with_name("ucsn-reviewed.json")
EXTENSIONS = (".md", ".mdx", ".markdown", ".html", ".htm", ".txt",
              ".rst", ".adoc", ".pdf", ".docx", ".odt")


def revision(value):
    if not re.fullmatch("[a-f0-9]{40}", value):
        raise ValueError("Invalid reviewed commit")
    return value


def fetch(repo, path):
    request = Request(f"https://api.github.com/repos/{OWNER}/{repo}/{path}",
                      headers={"Accept": "application/vnd.github+json",
                               "User-Agent": "ucsn-docs-review"})
    if os.getenv("GH_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def documents(repo, sha):
    data = fetch(repo, f"git/trees/{revision(sha)}?recursive=1")
    if data.get("truncated") is not False:
        raise ValueError("Incomplete tree for " + repo)
    docs = {}
    for entry in data["tree"]:
        path = entry["path"]
        if entry["type"] == "blob" and not path.startswith(".github/") and (
                path.lower().endswith(EXTENSIONS) or path.startswith(("docs/", "decisions/"))):
            docs[path] = (entry["mode"], entry["sha"])
    if "README.md" not in docs or not any(p.startswith("docs/") for p in docs):
        raise ValueError("Missing documentation tree for " + repo)
    return docs


def changes(old, new):
    return [(("A" if p not in old else "D" if p not in new else "M"), p)
            for p in sorted(old.keys() | new.keys()) if old.get(p) != new.get(p)]


def review(local, pins):
    peer, branches = PEERS[local]
    if pins.keys() != branches:
        raise ValueError("Check branch list in ucsn-reviewed.json")
    report = []
    for branch in sorted(branches):
        base = revision(pins[branch])
        tip = revision(fetch(peer, "branches/" + branch)["commit"]["sha"])
        old = documents(peer, base)
        new = old if tip == base else documents(peer, tip)
        delta = changes(old, new)
        url = f"https://github.com/{OWNER}/{peer}/compare/{base}..{tip}"
        message = f"{peer}/{branch} {base[:8]} → {tip[:8]} | {len(new)} docs | {len(delta)} changes"
        print(message)
        report.append(f"### [{message}]({url})\n")
        if delta:
            print("::warning file=.github/ucsn-reviewed.json::Review required. " + message)
            report.append("Áttekintés szükséges / Review required. A added, M modified, D deleted.\n")
            for status, path in delta:
                line = status + " " + json.dumps(path, ensure_ascii=False)
                print(line)
                report.append("- <code>" + html.escape(line) + "</code>")
    return "\n".join(report) + "\n"


if __name__ == "__main__":
    local = os.environ["GITHUB_REPOSITORY"].split("/")[-1]
    result = review(local, json.loads(PINS.read_text(encoding="utf-8")))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(result)
