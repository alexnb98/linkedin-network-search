---
name: linkedin-network-search
description: Use when someone wants to use their own LinkedIn network for a career move - finding people in target roles or companies for a job change, getting warm intros through 2nd-degree connections, or finding freelance clients among owners and founders they are connected to. Also use when they share a LinkedIn Connections.csv or data export, ask "who in my network can help me get into X", "who could hire me as a freelancer", or want outreach messages drafted for contacts.
compatibility: Works in Claude Code, Codex and Antigravity. Needs Python 3.9+ and, for the full version, a browser tool that can read pages in the user's own logged-in browser (Claude in Chrome, Codex @Chrome, Antigravity browser or Chrome DevTools MCP). Without one it runs on pasted text.
---

# LinkedIn network search

Turns a person's own LinkedIn network into a short list of people to message,
why each one, and a ready draft, shown as one page that opens in the browser.
Two goals, one or both per run: **new job** (roles, companies, intros) and
**freelance** (owners and founders who might buy the offer).

## Rules that never bend

- **Never click Connect, Message, Follow, Send or any button on LinkedIn.** Only
  navigate, scroll and read. The user sends every message by hand.
- **Stay small.** Per run: the connections list once (≈1 scroll step per 10
  people), up to 10 search pages for colleague labels, up to 4 search pages for
  2nd-degree people, up to 10 profile pages. Wait 2-5 s between page loads.
  Never read every profile.
- **Stop at once** on a CAPTCHA, "unusual activity", a security check or a
  rate-limit notice, and on a login wall that appears mid-run. Tell the user;
  don't retry that day. Never log in for them. (Being logged out before you
  start is not a stop: step 0 asks them to log in once.)
- **The data stays on this machine.** Save it in `~/.linkedin-network/`
  (`chmod 700`), never in a git repo. Never pass it to any other model, agent
  or service beyond the one you are running in. Repo examples use made-up names only.
- In your first reply (with the step 0 result) tell the user once, plainly:
  LinkedIn's rules ban extensions that scrape or automate (help article a1341387). Reading at this volume is low risk, not no
  risk. Reported restrictions mostly follow bulk invites/messages or full-list
  exports, and usually lift within a week.

Scripts live in `scripts/` next to this file; run them with `python3 -I`.

## 0. Setup check (first run, or when something fails)

1. Run `python3 -I scripts/doctor.py`. Fix any `NO` line with the `fix` it prints.
2. Check your own browser tool: open `https://www.linkedin.com/feed/` and read
   the page text. Three outcomes, say which in one line:
   - **Works and logged in** (a feed appears): full mode.
   - **No browser tool, or it isn't connected:** give the one fix for your agent
     (from `doctor.py --json`, `browser_tool.fix`), then offer to continue in
     no-browser mode right away.
   - **Login page:** ask the user to log in in that browser and say "done", and
     start the goal questions (step 1) while you wait. Never type their
     password. After "done", check once more; still logged out, or they'd rather
     not: no-browser mode.
3. **No-browser mode** (any agent, any time): the user copies their connections
   page (My Network → Connections, scroll down, Cmd/Ctrl+A, Cmd/Ctrl+C) and
   pastes it, or attaches an old `Connections.csv`. Check the paste: say how many
   people you found and name the first three; fewer than expected means they
   should scroll further and copy again. Save it as in step 2 (no write access?
   keep it in this conversation only and say so), then go on with step 3.
   Without a browser: ask for their current and past employers instead of
   reading their profile, and turn every search in steps 3 and 5 into a
   handoff: "Open this link: <search URL>. Select all, copy, paste it here."
   Photos are skipped.

## 1. Define the goal (short, one question at a time)

The goal heads the page and drives every search, so get it sharp first.
Skip any question their request already answers ("help me get into UX
research" answers 1 and 2: confirm, don't re-ask). Ask the rest one at a time,
each with 2-4 example answers they can pick or edit:

1. **What are you after?** A new job, freelance clients, or both.
2. **Job:** which role, in a few words ("content strategist", "product marketing").
   **Freelance:** what you'd do for whom ("websites and copy for small businesses").
3. **What must the place have?** One or two must-haves: a mission, a size, a
   city or remote, an industry. If they share a values or energy profile (for
   example from Purposeful), pull the must-haves from it and ask them to confirm.

Then write each goal as ONE line of up to 12 words, with one or two key words
in `*…*` (the page shows them in italic serif), and ask "Is this your goal?"
with the line shown. Example: `A content strategy role at a company that *helps people learn*`.
Turn the answers into search terms yourself: 2-4 title phrases, target
companies or kinds of company, location. Don't ask for employers (step 3 finds
them) or the drafts' language (default: each contact's headline language).

## 2. Get the list of connections

Pick the first that works:

| Source | When | How |
|---|---|---|
| `Connections.csv` with Company/Position | export made before 20 Dec 2026 | `python3 -I scripts/connections.py inspect FILE` |
| Their connections page via your browser tool | full mode (step 0) | see below |
| Pasted text | no-browser mode | user copies the connections page and pastes |

From 20 Dec 2026 LinkedIn's export has only name, profile URL and date
(no company, no title). `inspect` says `mode: reduced` for such a file. Merge an
old export with a new one by passing both files: older titles fill the gaps.

**Browser route:** open `https://www.linkedin.com/mynetwork/invite-connect/connections/`.
Run `await` + the contents of `scripts/collect_connections.js` with your
browser's run-JavaScript tool (no JS tool: scroll the page yourself, then read it as text);
repeat until it returns `done: true` (it scrolls 8 steps per call, 2-5 s apart,
and stops on any challenge). Then run `scripts/export_connections.js`, read the
page text (`get_page_text` in Claude in Chrome), and write the lines between `LNS-BEGIN` and `LNS-END`
to `~/.linkedin-network/connections-YYYY-MM-DD.txt` under a `#` header line.
Every later step works on that file: one LinkedIn pass per refresh, not per question.

## 3. Label colleagues and ex-colleagues

Headlines miss this, and it changes everything (you don't ask a current
colleague how to get hired at your own company; an ex-colleague is the warmest
contact you have).

1. Read `linkedin.com/in/me/details/experience/` as page text (`get_page_text` in Claude in Chrome) → employers.
2. Per employer: `linkedin.com/search/results/people/?keywords=EMPLOYER&network=%5B%22F%22%5D&page=N`.
   Read as page text (`get_page_text` in Claude in Chrome); each card has a `Current: … at X` or `Past: … at X`
   line. Go page by page; stop at the first page with no such line, or at 10.
3. Save `~/.linkedin-network/relations-YYYY-MM-DD.txt` as `name » colleague (X)` /
   `name » ex-colleague (X, role)`.

## 4. Match (script first, judgment second)

```bash
python3 -I scripts/connections.py roles FILE --terms "content strategist,product marketing manager" \
  --adjacent "content,brand,communications" --companies "Acme,Globex" --exclude "CURRENT EMPLOYER"
python3 -I scripts/connections.py owners FILE --buyers "head of marketing,marketing manager" --exclude "CURRENT EMPLOYER"
```

`--terms` must be real title phrases ("product manager", not "product": a bare
word pulls in designers and salespeople). Then read every hit yourself:

- New job: drop current colleagues and pure keyword matches. Keep people in the
  target role, people at target companies, and ex-colleagues who made a similar move.
- Freelance: sort into **likely clients** (owners of small businesses whose work
  matches the offer), **partners** (people who already sell the same thing:
  refer, don't pitch) and **unsure**. Also scan non-owner headlines for own
  practices the script misses ("eigene Kanzlei", "my studio").
- Count which industries the owners are in; the biggest group may be a niche.

## 5. 2nd-degree people (2-4 searches, page 1 only)

`linkedin.com/search/results/people/?keywords=TITLE%20COMPANY&network=%5B%22S%22%5D&geoUrn=%5B%22GEO%22%5D`
(Germany `101282230`, UK `101165590`). Each card names the mutual connections:
that person is the intro. Search by **title + company**; topic words like
"mental health" match anywhere on a profile and return generic results.
Prefer intros through an ex-colleague or someone the user knows well.

## 6. Drafts

- **Advice request (1st degree):** under 75 words, one question they can answer
  in a minute, one line on why them (shared past, their move, their company).
  No CV, no "pick your brain", no job ask.
- **Intro request (to the mutual):** two sentences to the mutual plus a
  forwardable 1-2 line blurb in quotes.
- **Freelance:** 3-4 lines: what you do in their words, one example task, a free
  30-minute look at one workflow, "no pitch". For partners: offer referrals both ways.
- Match their language and the warmth of the relationship. Never invent facts
  about them; if unsure, ask the user.

## 7. Photos (optional, shortlist only)

Per shortlisted person, and per mutual in a `via`, one name search
(`/search/results/people/?keywords=FIRST%20LAST&network=%5B%22F%22%5D`, `S` for 2nd degree),
wait 3 s, run `scripts/photo_snapshot.js` with `__NAME__` replaced. Never open
their profile for this: profile visits notify them. Then run
`scripts/photo_copy_button.js`, click the button by `find` ref, and save:

```bash
pbpaste | python3 -I scripts/save_photos.py ~/.linkedin-network/photos-DATE.json
```

(`pbpaste` needs the shell sandbox off.) Never retype image data by hand: it
corrupts. Clean up in the tab: remove `#lns-copy` and the `lns-` sessionStorage keys.

## 8. The page

Write a plan JSON (shape in `examples/plan.sample.json`: goals → people with
`why`, `message`, `relation` or `via`, `url`), 4-6 people per goal, best first.
Mark one or two words of each goal with `*…*` for the italic serif accent.
Then:

```bash
python3 -I scripts/render_page.py ~/.linkedin-network/plan-DATE.json ~/.linkedin-network/plan-DATE.html \
  --photos ~/.linkedin-network/photos-DATE.json
open ~/.linkedin-network/plan-DATE.html
```

Default theme `purposeful` follows the Purposeful design system (white cards on
`#fafafa`, Inter with an italic Instrument Serif accent, navy `#172B36` pill
buttons, mint markers, coral-to-gold only on the "sent" progress bar). `--theme paper`
is an editorial list. Each person gets Copy message, Open profile and Mark as
sent; ticks stay in that browser only. Reply in chat with 2 lines: where the
page is and what to do first.

## Common mistakes

| Mistake | Fix |
|---|---|
| Suggesting a current colleague for a job search | Run step 3 before ranking |
| "Vice President" or "Principal Engineer" counted as owner | Script excludes these; still read the list |
| Topic keywords in 2nd-degree search | Search title + company |
| Pasting the JS result to get rows (Claude in Chrome cuts it at ~1000 chars) | Use `export_connections.js`, then read the page text |
| Skipping step 0 and failing halfway | Run the doctor and the browser check first |
| Re-reading LinkedIn for each new question | Work from the saved file |
