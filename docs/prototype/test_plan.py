"""Check stable sprint and question IDs, including cross-language parity."""
from pathlib import Path
import re
import unittest

DOC = Path(__file__).parent


class PlanTest(unittest.TestCase):
    def collect(self, suffix):
        plan = (DOC / ("SPRINTS" + suffix)).read_text(encoding="utf-8")
        register = (DOC / ("QUESTIONS" + suffix)).read_text(encoding="utf-8")
        sprints = re.findall(r'<a id="(s\d+)"></a>\n### (S\d+) ', plan)
        self.assertEqual(sprints, [(f"s{i:02}", f"S{i:02}") for i in range(1, 11)])
        rows = []
        section = None
        for line in register.splitlines():
            if line.startswith("## "):
                match = re.match(r"## \[(S\d+) ", line)
                section = match[1] if match else "LIVE"
            if line.startswith('| <a id="q'):
                m = re.fullmatch(r'\| <a id="(q\d+)"></a>(Q\d+) \| ([DM]) \| (.+) \|', line)
                self.assertIsNotNone(m)
                self.assertEqual(m[1], m[2].lower())
                rows.append((m[2], section, m[3]))
        self.assertGreaterEqual(len(rows), 72)
        self.assertEqual(sorted(x[0] for x in rows), sorted([f"Q{i:02}" for i in range(1, len(rows)+1)]))
        self.assertEqual({x[1] for x in rows}, {"LIVE", *(x[1] for x in sprints)})
        for text, other, stem in [(plan, register, "QUESTIONS"), (register, plan, "SPRINTS")]:
            for anchor in re.findall(re.escape(stem + suffix) + r"#(\w+)", text):
                self.assertIn(f'<a id="{anchor}"></a>', other)
        for n, section, kind in rows:
            if 61 <= int(n[1:]) <= 72:
                part = plan.split("### " + section + " ", 1)[1].split("\n### ", 1)[0]
                self.assertIn(f"(QUESTIONS{suffix}#{n.lower()})", part)
        for kind in "DM":
            count = sum(row[2] == kind for row in rows)
            self.assertRegex(register, rf"\*\*{count} [^*]+\({kind}\)\*\*")
        return rows

    def test_sprint_links_and_decision_types(self):
        self.assertEqual(self.collect(".md"), self.collect(".en.md"))
