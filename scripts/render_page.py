#!/usr/bin/env python3
"""Render a next-actions page (HTML) from a plan JSON. Standard library only.

  python3 -I render_page.py PLAN.json OUT.html [--theme purposeful|paper]

Plan shape (see examples/plan.sample.json):
  {"date": "1 Dec 2026", "stats": "263 connections read",
   "goals": [{"label": "New job", "goal": "...", "people": [
       {"name": "...", "relation": "ex-colleague", "role": "...", "why": "...",
        "via": "", "message": "...", "url": "https://www.linkedin.com/in/..."}]}]}
A person with "via" is a 2nd-degree contact: the message goes to the "via" person.
The page is a local file: nothing is sent anywhere. "Sent" ticks are kept in the
browser's localStorage only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

THEMES = {
    "purposeful": """
:root{--ink:#172b36;--ink-hover:#0f1d26;--ink-soft:#404040;--ink-mid:#525252;--ink-muted:#737373;--ink-faint:#a3a3a3;
--line:#e5e5e5;--line-soft:#f0f0f0;--bg:#ffffff;--bg-soft:#fafafa;--mint:#f1f6f4;--mint-ink:#13453a;
--warm-1:#e0655a;--warm-2:#ea9457;--warm-3:#f3c64c;--ease:cubic-bezier(.23,1,.32,1)}
body{margin:0;background:var(--bg-soft);color:var(--ink);font:16px/1.6 "Inter",ui-sans-serif,system-ui,sans-serif;
-webkit-font-smoothing:antialiased;font-feature-settings:"ss01","cv11"}
.wrap{max-width:640px;margin:0 auto;padding:64px 20px 96px}
.eyebrow{font-size:12px;font-weight:500;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-faint)}
h1{font-size:40px;line-height:1.08;font-weight:800;letter-spacing:-.035em;margin:14px 0 12px;color:var(--ink)}
h1 em{font-family:"Instrument Serif",Georgia,serif;font-style:italic;font-weight:400;letter-spacing:-.01em}
.stats{color:var(--ink-mid);font-size:16px;line-height:1.55}
.progress{display:flex;align-items:center;gap:12px;margin:20px 0 0;font-size:13px;color:var(--ink-muted)}
.bar{flex:1;height:6px;border-radius:999px;background:var(--line-soft);overflow:hidden}
.bar i{display:block;height:100%;width:0;border-radius:999px;background:linear-gradient(90deg,var(--warm-1),var(--warm-2) 55%,var(--warm-3));transition:width .5s var(--ease)}
.tabs{display:inline-flex;gap:4px;padding:4px;margin:0 0 36px;border-radius:999px;background:var(--bg);border:1px solid var(--line)}
.tab{border:0;background:transparent;font:inherit;font-size:14px;font-weight:500;color:var(--ink-muted);padding:0 20px;min-height:40px;border-radius:999px;cursor:pointer;transition:background .18s ease,color .18s ease}
.tab[aria-selected=true]{background:var(--ink);color:#fff}
.section{margin:40px 4px 16px}
.section h2{font-size:20px;line-height:1.3;font-weight:700;letter-spacing:-.015em;color:var(--ink);margin:0}
.section p{font-size:14px;color:var(--ink-muted);margin:2px 0 0}
.card{position:relative;background:var(--bg);border:1px solid rgba(23,43,54,.06);border-radius:28px;padding:28px;margin-bottom:16px;
box-shadow:0 24px 80px -34px rgba(23,43,54,.2);transition:opacity .25s var(--ease),transform .2s var(--ease)}
@media (hover:hover) and (pointer:fine){.card:hover{transform:translateY(-2px)}}
.card.done{opacity:.5}
.num{position:absolute;top:22px;right:28px;font-family:"Instrument Serif",Georgia,serif;font-style:italic;font-size:34px;line-height:1;color:var(--line)}
.head{display:flex;gap:16px;align-items:center;padding-right:40px}
.avatar{flex:none;width:56px;height:56px;border-radius:50%;display:grid;place-items:center;font-weight:600;font-size:17px;
background:var(--mint);color:var(--mint-ink);overflow:hidden}
.avatar img{width:100%;height:100%;object-fit:cover;display:block}
.name{font-weight:700;font-size:18px;letter-spacing:-.01em;color:var(--ink)}
.role{color:var(--ink-muted);font-size:14px;line-height:1.45;margin-top:2px}
.chip{display:inline-block;font-size:12px;font-weight:500;padding:3px 10px;border-radius:999px;background:var(--mint);color:var(--mint-ink);margin-left:8px;vertical-align:2px}
.chip.via{background:var(--bg-soft);color:var(--ink-mid);border:1px solid var(--line);display:inline-flex;align-items:center;gap:6px;padding:3px 10px 3px 3px}
.chip .mini{width:20px;height:20px;border-radius:50%;object-fit:cover;display:block}
.why{margin:18px 0 0;font-size:16px;line-height:1.55;color:var(--ink-mid)}
details{margin-top:14px}
summary{cursor:pointer;color:var(--ink);font-size:14px;font-weight:500;list-style:none;display:inline-flex;align-items:center;gap:6px;min-height:32px}
summary::-webkit-details-marker{display:none}
summary::after{content:"";width:7px;height:7px;border-right:1.6px solid currentColor;border-bottom:1.6px solid currentColor;transform:rotate(45deg) translateY(-2px);transition:transform .2s var(--ease)}
details[open] summary::after{transform:rotate(225deg) translateY(-1px)}
.draft{white-space:pre-wrap;background:var(--bg-soft);border:1px solid var(--line-soft);border-radius:16px;padding:16px 18px;margin-top:10px;font-size:15px;line-height:1.55;color:var(--ink-soft)}
.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}
.btn{font:inherit;font-size:14px;font-weight:500;border-radius:999px;padding:0 20px;min-height:44px;cursor:pointer;border:1.5px solid transparent;
transition:transform .16s var(--ease),background .18s ease,border-color .18s ease;text-decoration:none;display:inline-flex;align-items:center;white-space:nowrap}
.btn:active{transform:scale(.97)}
.primary{background:var(--ink);color:#fff;box-shadow:0 8px 20px rgba(23,43,54,.22)}
.primary:hover{background:var(--ink-hover)}
.ghost{background:transparent;border-color:var(--line);color:var(--ink)}
.ghost:hover{border-color:var(--ink);background:var(--bg-soft)}
.sent[aria-pressed=true]{background:var(--mint);border-color:var(--mint);color:var(--mint-ink)}
.foot{margin-top:48px;color:var(--ink-faint);font-size:13px;text-align:center;line-height:1.6}
.card{animation:in .3s var(--ease) both}
@keyframes in{from{opacity:0;transform:translateY(8px)}}
@media (max-width:520px){h1{font-size:32px}.card{padding:22px;border-radius:24px}.num{right:22px;top:18px;font-size:28px}}
@media (prefers-reduced-motion:reduce){.card{animation:none}.card:hover{transform:none}}
""",
    "paper": """
:root{--ink:#1b1a17;--muted:#6e6a62;--soft:#9b968c;--rule:#e4e0d6;--bg:#fbfaf6;--accent:#c2410c;
--ease:cubic-bezier(.23,1,.32,1)}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 "Inter",ui-sans-serif,system-ui,sans-serif}
.wrap{max-width:720px;margin:0 auto;padding:56px 20px 88px}
.eyebrow{font:500 11px/1 "JetBrains Mono",ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--soft)}
h1{font-family:"Instrument Serif",Georgia,serif;font-weight:400;font-size:44px;line-height:1.05;letter-spacing:-.01em;margin:14px 0 10px}
.stats{color:var(--muted);font-size:14px}
.tabs{display:flex;gap:24px;border-bottom:1px solid var(--rule);margin:0 0 32px}
.tab{border:0;background:none;font:inherit;font-size:15px;color:var(--soft);padding:12px 0;cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px;min-height:44px}
.tab[aria-selected=true]{color:var(--ink);border-bottom-color:var(--ink)}
.section{margin:36px 0 4px}
.section h2{font-family:"Instrument Serif",Georgia,serif;font-weight:400;font-size:26px;line-height:1.2;margin:0}
.section p{font-size:14px;color:var(--muted);margin:2px 0 0}
.card{display:grid;grid-template-columns:36px 1fr;column-gap:12px;padding:22px 0;border-bottom:1px solid var(--rule);transition:opacity .25s var(--ease)}
.card.done{opacity:.4}
.card.done .name{text-decoration:line-through;text-decoration-color:var(--accent)}
.num{font:500 13px/1.9 "JetBrains Mono",ui-monospace,monospace;color:var(--accent)}
.head{display:block}
.avatar{display:none}
.name{font-weight:600;font-size:17px}
.role{color:var(--muted);font-size:13.5px}
.chip{font:500 11px/1 "JetBrains Mono",ui-monospace,monospace;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-left:8px;vertical-align:2px}
.chip.via{color:var(--accent)}
.chip .mini{width:16px;height:16px;border-radius:50%;vertical-align:-3px;margin-right:4px}
.why{margin:10px 0 0;font-size:15px}
.body{grid-column:2}
details{margin-top:10px}
summary{cursor:pointer;color:var(--muted);font-size:14px;list-style:none;text-decoration:underline;text-decoration-color:var(--rule);text-underline-offset:4px}
summary::-webkit-details-marker{display:none}
.draft{white-space:pre-wrap;border-left:2px solid var(--accent);padding:4px 0 4px 16px;margin-top:12px;font-size:14.5px;color:#34312c}
.actions{display:flex;gap:16px;flex-wrap:wrap;margin-top:14px;align-items:center}
.btn{font:inherit;font-size:14px;background:none;border:0;padding:0;min-height:32px;cursor:pointer;color:var(--ink);text-decoration:none;
transition:transform .16s var(--ease)}
.btn:active{transform:scale(.97)}
.primary{background:var(--ink);color:var(--bg);padding:0 16px;border-radius:6px;display:inline-flex;align-items:center;min-height:36px}
.ghost{text-decoration:underline;text-underline-offset:4px;text-decoration-color:var(--rule);display:inline-flex;align-items:center;min-height:36px}
.sent[aria-pressed=true]{color:var(--accent)}
.foot{margin-top:48px;color:var(--soft);font-size:13px}
@media (max-width:520px){h1{font-size:36px}}
""",
}

FONTS = {
    "purposeful": '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">',
    "paper": '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">',
}

SCRIPT = """
const KEY='lns-sent:';
function tally(){const all=document.querySelectorAll('.panel:not([hidden]) .card');const done=document.querySelectorAll('.panel:not([hidden]) .card.done');
const pn=document.querySelector('.panel:not([hidden])');if(!pn)return;const b=pn.querySelector('.bar i'),c=pn.querySelector('.count');if(!b)return;b.style.width=(all.length?done.length/all.length*100:0)+'%';c.textContent=done.length+' of '+all.length+' sent';}
function store(k,v){try{v?localStorage.setItem(KEY+k,'1'):localStorage.removeItem(KEY+k)}catch(e){}}
function read(k){try{return localStorage.getItem(KEY+k)==='1'}catch(e){return false}}
document.querySelectorAll('.tab').forEach(t=>t.addEventListener('click',()=>{
  document.querySelectorAll('.tab').forEach(x=>x.setAttribute('aria-selected',x===t));
  document.querySelectorAll('.panel').forEach(p=>p.hidden=p.id!==t.dataset.panel);tally();}));
document.querySelectorAll('.copy').forEach(b=>b.addEventListener('click',async()=>{
  const txt=b.closest('.card').querySelector('.draft').innerText;
  try{await navigator.clipboard.writeText(txt)}catch(e){const r=document.createRange();r.selectNodeContents(b.closest('.card').querySelector('.draft'));const s=getSelection();s.removeAllRanges();s.addRange(r);document.execCommand('copy');s.removeAllRanges()}
  const o=b.textContent;b.textContent='Copied';setTimeout(()=>b.textContent=o,1400);}));
document.querySelectorAll('.sent').forEach(b=>{const card=b.closest('.card');const k=card.dataset.key;
  const set=v=>{b.setAttribute('aria-pressed',v);card.classList.toggle('done',v);b.textContent=v?'Sent ✓':'Mark as sent'};
  set(read(k));b.addEventListener('click',()=>{const v=b.getAttribute('aria-pressed')!=='true';set(v);store(k,v);tally()});});
tally();
"""


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def initials(name: str) -> str:
    parts = [p for p in re.split(r"\s+", re.sub(r"[^\w\s-]", "", name)) if p]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper() if parts else "?"


def accent(text: str) -> str:
    """Escape, then turn *word* into an italic serif accent."""
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", esc(text))


def person_card(p: dict, i: int, photos: dict | None = None) -> str:
    via = p.get("via")
    via_photo = (photos or {}).get(via, "") if via else ""
    via_img = f'<img class="mini" src="{esc(via_photo)}" alt="">' if via_photo.startswith("data:image/") else ""
    chip = f'<span class="chip via">{via_img}via {esc(via)}</span>' if via else (
        f'<span class="chip">{esc(p.get("relation"))}</span>' if p.get("relation") else "")
    to = f"Message to {esc(via)}" if via else "Message"
    url = p.get("url") or ""
    profile = f'<a class="btn ghost" href="{esc(url)}" target="_blank" rel="noopener">Open profile</a>' if url else ""
    key = esc(url or p["name"])
    photo = (photos or {}).get(p["name"], "")
    avatar = (f'<img src="{esc(photo)}" alt="" onerror="this.replaceWith(document.createTextNode(\'{esc(initials(p["name"]))}\'))">' if photo.startswith("data:image/") else esc(initials(p["name"])))
    return f"""
<article class="card" data-key="{key}" style="animation-delay:{min(i, 8) * 45}ms">
  <span class="num" aria-hidden="true">{i + 1}</span>
  <div class="body">
    <div class="head"><div class="avatar" aria-hidden="true">{avatar}</div>
      <div><div class="name">{esc(p['name'])}{chip}</div><div class="role">{esc(p.get('role'))}</div></div></div>
    <p class="why">{esc(p.get('why'))}</p>
    <details><summary>{to}</summary><div class="draft">{esc(p.get('message'))}</div></details>
    <div class="actions"><button class="btn primary copy" type="button">Copy message</button>{profile}
      <button class="btn ghost sent" type="button" aria-pressed="false">Mark as sent</button></div>
  </div>
</article>"""


def render(plan: dict, theme: str, photos: dict | None = None) -> str:
    goals = plan["goals"]
    tabs, panels = [], []
    for gi, g in enumerate(goals):
        pid = f"g{gi}"
        tabs.append(f'<button class="tab" role="tab" data-panel="{pid}" aria-selected="{str(gi == 0).lower()}">{esc(g["label"])}</button>')
        direct = [p for p in g["people"] if not p.get("via")]
        intros = [p for p in g["people"] if p.get("via")]
        body = []
        n = 0
        if direct:
            body.append('<div class="section"><h2>Message directly</h2><p>Your 1st-degree connections</p></div>')
            for p in direct:
                body.append(person_card(p, n, photos)); n += 1
        if intros:
            body.append('<div class="section"><h2>Ask for an intro</h2><p>2nd-degree, through someone you both know</p></div>')
            for p in intros:
                body.append(person_card(p, n, photos)); n += 1
        panels.append(f'<section class="panel" id="{pid}" {"hidden" if gi else ""}>'
                      f'<div class="eyebrow goal-label">Your goal</div><h1>{accent(g["goal"])}</h1>{"".join(body)}</section>')
    tabbar = f'<div class="tabs" role="tablist">{"".join(tabs)}</div>' if len(goals) > 1 else ""
    # When there are several goals, the goal heading lives inside each panel; tabs sit above it.
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Your next messages</title>{FONTS[theme]}
<style>*{{box-sizing:border-box}}{THEMES[theme]}</style></head><body><main class="wrap">
{tabbar}
{''.join(panels)}
<p class="foot">{esc(plan.get('date'))} · {esc(plan.get('stats'))}<br>Drafts only. You send each message yourself, from LinkedIn.</p>
</main><script>{SCRIPT}</script></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("out")
    ap.add_argument("--theme", choices=sorted(THEMES), default="purposeful")
    ap.add_argument("--photos", help="JSON {name: data:image/... URI} from the photo step (optional)")
    a = ap.parse_args(argv)
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    photos = json.loads(Path(a.photos).read_text(encoding="utf-8")) if a.photos else None
    Path(a.out).write_text(render(plan, a.theme, photos), encoding="utf-8")
    print(a.out)


if __name__ == "__main__":
    main()
