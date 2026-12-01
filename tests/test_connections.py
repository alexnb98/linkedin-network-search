"""Run: python3 -I -m unittest discover -s tests  (from the skill folder)"""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import connections as c  # noqa: E402

FULL = str(ROOT / "examples" / "Connections.sample.csv")
REDUCED = str(ROOT / "examples" / "Connections.reduced.sample.csv")


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c.main([*argv, "--json"])
    return json.loads(buf.getvalue())


class ParseTests(unittest.TestCase):
    def test_skips_notes_block(self):
        exp = c.read_export(FULL)
        self.assertEqual(exp["skipped_note_lines"], 3)
        self.assertEqual(len(exp["rows"]), 21)
        self.assertTrue(exp["has_titles"])

    def test_never_keeps_email(self):
        for r in c.read_export(FULL)["rows"]:
            self.assertNotIn("email", r)

    def test_reduced_export_detected(self):
        out = run("inspect", REDUCED)
        self.assertFalse(out["files"][0]["has_company_and_position"])
        self.assertTrue(out["mode_hint"].startswith("reduced"))

    def test_merge_fills_titles_from_older_export(self):
        rows, _ = c.load([REDUCED, FULL])
        ada = next(r for r in rows if r["name"] == "Ada Fictional")
        self.assertEqual(ada["position"], "Content Strategist")
        tom = next(r for r in rows if r["name"] == "Tom Newcontact")
        self.assertEqual(tom["position"], "")


class HeadlineTests(unittest.TestCase):
    def test_company_from_headline(self):
        cases = {
            "Senior PM at Acme | ex-Foo": "Acme",
            "Head of Growth @ FinCo I Funding for SMEs": "FinCo",
            "Lifecycle Manager bei Beispiel GmbH": "Beispiel GmbH",
            "Founder of visibly AI": "visibly AI",
            "Product Designer": "",
        }
        for headline, company in cases.items():
            self.assertEqual(c.split_headline(headline)[1], company, headline)

    def test_reads_collected_file(self):
        import tempfile, os
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("# collected\nAda Fictional » Content Strategist at Northwind » March 12, 2024 » example-ada\n")
        try:
            rows, _ = c.load([f.name])
        finally:
            os.unlink(f.name)
        self.assertEqual(rows[0]["company"], "Northwind")
        self.assertEqual(rows[0]["connected"], "2024-03-12")
        self.assertEqual(rows[0]["url"], "https://www.linkedin.com/in/example-ada")


class RolesTests(unittest.TestCase):
    def test_exact_title_beats_adjacent(self):
        out = run("roles", FULL, "--terms", "content strategist,product marketing", "--adjacent", "content,communications")
        names = [r["name"] for r in out["rows"]]
        self.assertEqual(out["rows"][0]["score"], 3)
        self.assertLess(names.index("Ben Sample"), names.index("Oli Mock"))

    def test_company_match(self):
        out = run("roles", FULL, "--companies", "Northwind")
        self.assertEqual({r["name"] for r in out["rows"]}, {"Ada Fictional", "Jo Invented", "Uma Lookalike"})


class OwnerTests(unittest.TestCase):
    def setUp(self):
        out = run("owners", FULL, "--buyers", "head of marketing")
        self.people = {p["name"]: p["kind"] for g in out["groups"] for p in g["people"]}

    def test_owner_titles(self):
        for n in ["Cleo Placeholder", "Fay Demo", "Gus Example", "Kai Madeup", "Lea Synth", "Nia Sampleton", "Raj Stub"]:
            self.assertEqual(self.people.get(n), "owner", n)

    def test_false_friends_excluded(self):
        for n in ["Hana Fakely", "Ivo Notreal", "Sam Faux", "Uma Lookalike", "Vic Lookalike", "Wes Lookalike"]:  # EA to CEO, Partner Manager, Partnerships Director, VP, Principal Engineer, President's Club
            self.assertNotIn(n, self.people)

    def test_solo_and_buyer(self):
        self.assertEqual(self.people["Eli Mockname"], "solo")
        self.assertEqual(self.people["Max Dummy"], "buyer")


if __name__ == "__main__":
    unittest.main()
