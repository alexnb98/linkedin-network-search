import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import doctor  # noqa: E402


class DoctorTests(unittest.TestCase):
    def test_browser_checks_are_never_marked_passed(self):
        r = doctor.check()
        browser = [c for c in r["checks"] if c["name"] in ("browser_tool", "linkedin_login")]
        self.assertEqual([c["ok"] for c in browser], [None, None])

    def test_fix_for_every_agent(self):
        fix = next(c for c in doctor.check()["checks"] if c["name"] == "browser_tool")["fix"]
        self.assertEqual(set(fix), {"claude-code", "codex", "antigravity", "other"})


if __name__ == "__main__":
    unittest.main()
