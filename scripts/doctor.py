#!/usr/bin/env python3
"""Setup check for linkedin-network-search. Standard library only.

  python3 -I doctor.py            # human-readable
  python3 -I doctor.py --json     # for the agent

Checks what a script can check (Python, the private data folder, saved data)
and prints the browser steps the agent must check itself, with the exact fix
per agent. Reports the first blocking problem first; never marks an unrun
check as passed.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

DATA = Path(os.path.expanduser("~/.linkedin-network"))

BROWSER_FIX = {
    "claude-code": "Install the Claude in Chrome extension (claude.com/chrome), then run /chrome "
                   "in Claude Code (or start it with `claude --chrome`). Needs a Claude plan login, not an API key.",
    "codex": "Codex app: Settings > Computer Use, install the browser extension, then write @Chrome in the chat.",
    "antigravity": "Personal account: use the built-in browser and log in to LinkedIn there once. "
                   "Otherwise: open chrome://inspect/#remote-debugging, turn it on, run /browser and click Allow (Chrome 144+).",
    "other": "Connect any browser tool that can open a page and read its text in your own logged-in browser, "
             "or use the no-browser mode (paste your connections page).",
}


def check() -> dict:
    checks = []

    ok_py = sys.version_info >= (3, 9)
    checks.append({"name": "python", "ok": ok_py,
                   "detail": sys.version.split()[0],
                   "fix": "" if ok_py else "Install Python 3.9 or newer (python.org/downloads)."})

    try:
        DATA.mkdir(mode=0o700, exist_ok=True)
        mode = stat.S_IMODE(DATA.stat().st_mode)
        if mode & 0o077:
            DATA.chmod(0o700)
        probe = DATA / ".write-test"
        probe.write_text("ok")
        probe.unlink()
        ok_dir, detail = True, f"{DATA} (private)"
    except OSError as e:
        ok_dir, detail = False, str(e)
    checks.append({"name": "data_folder", "ok": ok_dir, "detail": detail,
                   "fix": "" if ok_dir else f"Create {DATA} and make it writable for your user."})

    lists = sorted(DATA.glob("connections-*.txt")) + sorted(DATA.glob("*.csv")) if ok_dir else []
    checks.append({"name": "saved_list", "ok": bool(lists), "optional": True,
                   "detail": lists[-1].name if lists else "none yet",
                   "fix": "" if lists else "Normal on a first run: step 2 of the skill collects your list."})

    for name in ("browser_tool", "linkedin_login"):
        checks.append({"name": name, "ok": None, "detail": "not run: the agent checks this itself (SKILL.md step 0)",
                       "fix": BROWSER_FIX if name == "browser_tool" else
                       "Open linkedin.com in that browser and log in yourself. Never type the password for the user."})

    blocking = [c for c in checks if c["ok"] is False and not c.get("optional")]
    return {"ok": not blocking, "first_problem": blocking[0]["name"] if blocking else None, "checks": checks}


def main(argv=None):
    as_json = "--json" in (argv if argv is not None else sys.argv[1:])
    r = check()
    if as_json:
        print(json.dumps(r, indent=1))
        return
    for c in r["checks"]:
        mark = {True: "ok ", False: "NO ", None: "-- "}[c["ok"]]
        print(f"{mark}{c['name']}: {c['detail']}")
        if c["ok"] is False and c["fix"]:
            print(f"    fix: {c['fix']}")
    print("ready for the browser check" if r["ok"] else f"blocked by: {r['first_problem']}")


if __name__ == "__main__":
    main()
