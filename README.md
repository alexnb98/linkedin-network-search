# LinkedIn network search

![Claude Code reads your LinkedIn connections, finds who can help with your goal, and drafts a message you send yourself](docs/demo.gif)

Find out in seconds who in your network can help with your next career move.

Turn your own LinkedIn network into a short list of people to message for a
career move, why each one, and a draft you can send by hand. It works for two
goals:

- **New job:** people in the role you want, at companies you like, and
  ex-colleagues who made a similar move, plus warm intros to 2nd-degree people
  through someone you both know.
- **Freelance:** owners and founders in your network who might need what you
  offer, sorted into likely clients, partners and unsure.

The result is one page that opens in your browser:

![Example page with made-up people](docs/preview.png)

*All names in this repo are made up.*

## Two ways to use it

**No code (ChatGPT or Claude.ai):** copy your connections page from LinkedIn
and paste it with the prompt in [`prompts/paste-into-chatgpt.md`](prompts/paste-into-chatgpt.md).

**Claude Code, Codex or Antigravity (full version):** reads your list through
your own logged-in browser, labels colleagues and ex-colleagues, finds
2nd-degree people with the mutual connection who can introduce you, and builds
the page with photos.

## Install

You need Python 3.9+ and, for the full version, a browser your agent can use
that is logged in to LinkedIn.

1. Put this folder in your agent's skills folder:

   | Agent | Command |
   |---|---|
   | Claude Code | `git clone https://github.com/alexnb98/linkedin-network-search ~/.claude/skills/linkedin-network-search` |
   | Codex | `git clone https://github.com/alexnb98/linkedin-network-search ~/.agents/skills/linkedin-network-search` (restart Codex) |
   | Antigravity | `git clone https://github.com/alexnb98/linkedin-network-search ~/.gemini/config/skills/linkedin-network-search` (then `/skills reload`) |

2. Connect a browser:
   - **Claude Code:** install [Claude in Chrome](https://code.claude.com/docs/en/chrome), then run `/chrome` (or start with `claude --chrome`).
   - **Codex app:** Settings → Computer Use, install the browser extension, then write `@Chrome` in the chat.
   - **Antigravity:** use the built-in browser and log in to LinkedIn there once, or run `/browser` to connect your own Chrome.
3. Ask: *"Who in my LinkedIn network could help me move into product marketing?"*

On the first run the skill checks its own setup (`scripts/doctor.py` plus a
quick look at linkedin.com) and tells you in one line what's missing and how
to fix it. No browser? It carries on with your pasted connections page instead.

## How it works

1. **Your goal:** three questions, then one line ("A content strategy role at a
   company that *helps people learn*").
2. **Your list:** an old `Connections.csv` export if you have one, otherwise it
   scrolls your connections page once at a human pace and saves the list on your
   computer.
3. **Colleague labels:** reads your experience and runs one LinkedIn search per
   employer, so current colleagues are left out and ex-colleagues come first.
4. **Match:** `scripts/connections.py` filters by real job titles and owner
   titles (it ignores lookalikes like "Vice President" or "EA to the CEO");
   Claude then reads every hit and keeps only the ones that fit.
5. **2nd degree:** 2-4 LinkedIn searches by title and company; each result
   names the mutual connection.
6. **Drafts:** advice requests under 75 words with one question, forwardable
   intro requests, 4-line freelance notes.
7. **The page:** `scripts/render_page.py` turns the plan into one HTML file
   with Copy message, Open profile and Mark as sent.

## Rules it follows

- **It never sends, connects or messages.** It only opens pages, scrolls and
  reads. You send every message yourself.
- **It stays small:** about one scroll step per 10 connections, up to 10 search
  pages for colleague labels and 4 for 2nd-degree people, a few seconds apart,
  and it stops at once on a CAPTCHA, a security check or an "unusual activity"
  notice. It uses search results, not profile visits, so nobody sees you in
  "who viewed your profile".
- **Your data stays on your computer**, in `~/.linkedin-network/`. It is not
  sent to any other service or model.

**Know the risk.** LinkedIn's rules ban extensions that scrape or automate
activity ([help article](https://www.linkedin.com/help/linkedin/answer/a1341387)),
and Claude in Chrome is an extension. Reading at this volume is low risk, not
no risk. The restrictions people report mostly follow bulk invitations,
messages or full-list exports, and most lift within a week
([LinkedIn](https://www.linkedin.com/help/linkedin/answer/4800)). If you'd
rather take no risk, use the no-code version.

## LinkedIn's export change (20 Dec 2026)

From 20 December 2026, LinkedIn's data export no longer includes your
connections' company, title or email, only name, profile URL and the date you
connected ([LinkedIn](https://www.linkedin.com/help/linkedin/answer/a1339364)).
The skill detects such a file and reads your connections page instead. If you
have an older export, keep it: pass both files and the old titles fill the gaps.

## Files

| Path | What |
|---|---|
| `SKILL.md` | The skill Claude Code follows |
| `scripts/connections.py` | Reads exports and saved lists, filters by role or owner title |
| `scripts/collect_connections.js`, `export_connections.js` | Read your connections page while scrolling |
| `scripts/photo_snapshot.js`, `photo_copy_button.js`, `save_photos.py` | Small photos for the shortlist |
| `scripts/render_page.py` | Builds the page (`--theme purposeful` or `paper`) |
| `scripts/doctor.py` | Setup check with one fix per problem |
| `prompts/paste-into-chatgpt.md` | The no-code version |
| `examples/` | Made-up CSVs and a sample plan |
| `tests/` | `python3 -I -m unittest discover -s tests` |

## Something didn't work? Ideas?

This is early. If a step breaks or something could be better, please
[open an issue](https://github.com/alexnb98/linkedin-network-search/issues)
or send a pull request, even a small one. Never paste real names or
connection data into an issue; describe the problem with made-up examples.

## Credits

Ideas from [tdimino/linkedin-export](https://skills.sh/tdimino/claude-code-minoan/linkedin-export)
(parsing the data export) and [Anna Mills' LinkedIn search skill](https://annamills.substack.com/p/automating-linkedin-search-by-getting)
(stop on rate limits and CAPTCHAs, never log in for the user).

MIT licence.
