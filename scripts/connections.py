#!/usr/bin/env python3
"""Read a LinkedIn Connections.csv export and filter it locally.

Standard library only. Run with `python3 -I connections.py ...` so nothing
from the current folder is imported. It reads files and prints to stdout;
it never writes, uploads or contacts LinkedIn.

Commands
  inspect  FILE [FILE ...]                  what is in the export (format, counts, top companies/titles)
  roles    FILE [FILE ...] --terms "a,b"    connections whose title or company matches the terms
  owners   FILE [FILE ...]                  owners/founders/MDs (+ optional buyer titles), grouped by company

Several files are merged by profile URL: the newest export wins for the name
and date, and an older export fills Company/Position when the newer one has
none (LinkedIn removes those columns from exports made from 20 Dec 2026).
Email addresses are never read into memory.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

# Header aliases, lower-cased. English is what LinkedIn ships; the others are
# defensive in case a localised export appears.
ALIASES = {
    "first": ["first name", "vorname", "prénom", "nombre"],
    "last": ["last name", "nachname", "nom", "apellidos"],
    "url": ["url", "profile url", "linkedin profile url"],
    "company": ["company", "unternehmen", "firma", "entreprise", "empresa"],
    "position": ["position", "title", "job title", "titel", "poste", "cargo"],
    "connected": ["connected on", "verbunden am", "connecté le", "conectado el"],
}

OWNER_RX = re.compile(
    r"\b(co-?founder|founder|owner|ceo|chief executive|managing director|"
    r"geschäftsführer\w*|inhaber\w*|gründer\w*|proprietor|(?<!vice )president(?!.?s club)|"
    r"managing partner|founding partner|managing principal|self-employed|"
    r"freelance\w*|selbstständig\w*|selbständig\w*|directora? general|"
    r"fundador\w*|propriétaire|fondat\w*)\b|(^|[\s,/|(])md([\s,/|)]|$)",
    re.IGNORECASE,
)
# Titles that look like owner titles but are not.
NOT_OWNER_RX = re.compile(
    r"\b(founder'?s? (associate|office)|assistant to|ea to|executive assistant|"
    r"office of the ceo|partner manager|partner success|partnerships?)\b",
    re.IGNORECASE,
)
SOLO_RX = re.compile(r"\b(self-employed|freelance\w*|selbstständig\w*|selbständig\w*)\b", re.IGNORECASE)

DATE_FORMATS = ["%d %b %Y", "%d %B %Y", "%B %d, %Y", "%b %d, %Y", "%Y-%m-%d", "%m/%d/%Y", "%d.%m.%Y"]


def _parse_date(raw: str) -> str:
    raw = (raw or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw


def _map_header(header: list[str]) -> dict[str, int]:
    norm = [h.strip().lower().lstrip("﻿") for h in header]
    found: dict[str, int] = {}
    for key, names in ALIASES.items():
        for i, h in enumerate(norm):
            if h in names:
                found[key] = i
                break
    return found


COMPANY_RX = re.compile(r"(?:\bat\b|\bbei\b|\ben\b|@)\s*([^|·,;(]+)", re.IGNORECASE)
FOUNDER_OF_RX = re.compile(r"(?:founder|ceo|owner|gründer\w*)\s+of\s+([^|·,;(]+)", re.IGNORECASE)
# separators people use inside headlines: " I ", " l ", " - ", " – "
COMPANY_CUT = re.compile(r"\s(?:I|l|-|–|—)\s.*$")


def split_headline(headline: str) -> tuple[str, str]:
    """Best guess (position, company) from a LinkedIn headline.

    'Senior PM at Acme | ex-Foo' -> ('Senior PM at Acme | ex-Foo', 'Acme').
    The whole headline stays the position, because matching on it finds
    more than matching on a guessed title alone.
    """
    m = COMPANY_RX.search(headline or "") or FOUNDER_OF_RX.search(headline or "")
    company = COMPANY_CUT.sub("", m.group(1)).strip(" -–—.") if m else ""
    return headline or "", company[:80]


def read_collected(path: str) -> dict:
    """Read the file the Chrome collector produces: name » headline » connected » slug."""
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split("»")]
        if len(parts) < 4:
            continue
        name, headline, connected, slug = parts[0], " » ".join(parts[1:-2]), parts[-2], parts[-1]
        position, company = split_headline(headline)
        url = slug if slug.startswith("http") else f"https://www.linkedin.com/in/{slug}"
        rows.append({"name": name, "url": url, "company": company, "position": position,
                     "connected": _parse_date(connected), "source": Path(path).name})
    return {"path": path, "has_titles": True, "rows": rows, "skipped_note_lines": 0}


def read_export(path: str) -> dict:
    """Return {'path', 'has_titles', 'rows': [...], 'skipped_note_lines'}.

    LinkedIn puts a 'Notes:' block above the real header. Find the header by
    looking for the first line that maps to first+last name.
    """
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    first = next((l for l in text.splitlines() if l.strip() and not l.startswith("#")), "")
    if " » " in first:
        return read_collected(path)
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        try:
            cells = next(csv.reader([line]))
        except (csv.Error, StopIteration):
            continue
        m = _map_header(cells)
        if "first" in m and "last" in m:
            start = i
            break
    if start is None:
        raise SystemExit(f"{path}: no header row with First Name / Last Name found. Is this Connections.csv?")

    reader = csv.reader(io.StringIO("\n".join(lines[start:])))
    header = next(reader)
    m = _map_header(header)
    has_titles = "company" in m or "position" in m

    def cell(row, key):
        i = m.get(key)
        return row[i].strip() if i is not None and i < len(row) else ""

    rows = []
    for row in reader:
        if not any(c.strip() for c in row):
            continue
        name = f"{cell(row, 'first')} {cell(row, 'last')}".strip()
        if not name:
            continue
        rows.append(
            {
                "name": name,
                "url": cell(row, "url"),
                "company": cell(row, "company"),
                "position": cell(row, "position"),
                "connected": _parse_date(cell(row, "connected")),
                "source": Path(path).name,
            }
        )
    return {"path": path, "has_titles": has_titles, "rows": rows, "skipped_note_lines": start}


def load(paths: list[str]) -> tuple[list[dict], list[dict]]:
    """Merge exports by URL (or name when URL is missing)."""
    exports = [read_export(p) for p in paths]

    def newest(e):
        ds = [r["connected"] for r in e["rows"] if re.match(r"\d{4}-\d{2}-\d{2}", r["connected"])]
        return max(ds) if ds else ""

    # Oldest export first so the newest one wins on conflicts.
    exports.sort(key=newest)
    merged: dict[str, dict] = {}
    for exp in exports:
        for r in exp["rows"]:
            key = r["url"].rstrip("/").lower() or r["name"].lower()
            old = merged.get(key)
            if old is None:
                merged[key] = dict(r)
                continue
            # keep any company/position we already know
            for f in ("company", "position"):
                if not r[f] and old[f]:
                    r[f] = old[f]
                    r[f + "_from"] = old.get(f + "_from", old["source"])
            merged[key] = {**old, **r}
    return list(merged.values()), exports


def _terms(raw: str) -> list[str]:
    return [t.strip() for t in re.split(r"[,;\n]", raw or "") if t.strip()]


def _hit(text: str, term: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE) is not None


def _excluded(r, args) -> bool:
    ex = _terms(getattr(args, "exclude", ""))
    text = f"{r['company']} {r['position']}"
    return any(_hit(text, e) for e in ex)


def cmd_inspect(rows, exports, args):
    out = {
        "files": [
            {
                "file": Path(e["path"]).name,
                "connections": len(e["rows"]),
                "has_company_and_position": e["has_titles"],
                "note_lines_skipped": e["skipped_note_lines"],
            }
            for e in exports
        ],
        "connections_after_merge": len(rows),
        "with_title_or_company": sum(1 for r in rows if r["company"] or r["position"]),
    }
    dates = sorted(r["connected"] for r in rows if re.match(r"\d{4}-\d{2}-\d{2}", r["connected"]))
    if dates:
        out["connected_range"] = [dates[0], dates[-1]]
    out["top_companies"] = Counter(r["company"] for r in rows if r["company"]).most_common(args.top)
    words = Counter()
    for r in rows:
        for w in re.findall(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ&+-]{2,}", r["position"]):
            words[w.lower()] += 1
    stop = {"and", "the", "for", "und", "der", "die", "das", "von", "bei", "with", "des", "les"}
    out["top_title_words"] = [(w, n) for w, n in words.most_common(args.top + len(stop)) if w not in stop][: args.top]
    out["owner_like_titles"] = sum(1 for r in rows if _is_owner(r["position"]))
    out["mode_hint"] = (
        "full: Company/Position present"
        if out["with_title_or_company"]
        else "reduced: names + URLs only (export made on/after 20 Dec 2026?). Use the fallback in SKILL.md."
    )
    _emit(out, args)


def _is_owner(position: str) -> bool:
    return bool(position) and bool(OWNER_RX.search(position)) and not NOT_OWNER_RX.search(position)


def cmd_roles(rows, exports, args):
    titles = _terms(args.terms)
    adjacent = _terms(args.adjacent)
    companies = _terms(args.companies)
    if not (titles or adjacent or companies):
        raise SystemExit("roles: give at least one of --terms, --adjacent, --companies")
    hits = []
    for r in rows:
        if _excluded(r, args):
            continue
        score, why = 0, []
        for t in titles:
            if _hit(r["position"], t):
                score += 3
                why.append(f"title has '{t}'")
                break
        for t in adjacent if not score else []:
            if _hit(r["position"], t):
                score += 1
                why.append(f"title has adjacent '{t}'")
                break
        for c in companies:
            if _hit(r["company"], c):
                score += 2
                why.append(f"works at target '{c}'")
                break
        if score:
            hits.append({**_public(r), "score": score, "why": "; ".join(why)})
    hits.sort(key=lambda h: (-h["score"], h["company"].lower(), h["name"]))
    _emit({"matches": len(hits), "rows": hits[: args.limit]}, args)


def cmd_owners(rows, exports, args):
    buyers = _terms(args.buyers)
    groups: dict[str, list] = defaultdict(list)
    for r in rows:
        if _excluded(r, args):
            continue
        if _is_owner(r["position"]):
            kind = "solo" if SOLO_RX.search(r["position"]) else "owner"
        elif buyers and any(_hit(r["position"], b) for b in buyers):
            kind = "buyer"
        else:
            continue
        company = r["company"] or "(no company listed)"
        groups[company].append({**_public(r), "kind": kind})
    rank = {"owner": 0, "buyer": 1, "solo": 2}
    out = []
    for company, people in groups.items():
        people.sort(key=lambda p: (rank[p["kind"]], p["name"]))
        out.append({"company": company, "people": people, "best": min(rank[p["kind"]] for p in people)})
    out.sort(key=lambda g: (g["best"], -len(g["people"]), g["company"].lower()))
    for g in out:
        g.pop("best")
    counts = Counter(p["kind"] for g in out for p in g["people"])
    _emit({"companies": len(out), "people_by_kind": dict(counts), "groups": out[: args.limit]}, args)


def _public(r: dict) -> dict:
    d = {k: r[k] for k in ("name", "position", "company", "connected", "url")}
    if r.get("position_from") or r.get("company_from"):
        d["title_from_older_export"] = r.get("position_from") or r.get("company_from")
    return d


def _emit(obj, args):
    if args.json:
        json.dump(obj, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
        return
    # compact text for reading in a chat
    if "groups" in obj:
        print(f"{obj['companies']} companies, people by kind: {obj['people_by_kind']}")
        for g in obj["groups"]:
            print(f"\n## {g['company']}")
            for p in g["people"]:
                print(f"- [{p['kind']}] {p['name']} | {p['position']} | since {p['connected']} | {p['url']}")
    elif "rows" in obj:
        print(f"{obj['matches']} matches")
        for p in obj["rows"]:
            print(f"- ({p['score']}) {p['name']} | {p['position']} @ {p['company']} | {p['why']} | {p['url']}")
    else:
        for f in obj["files"]:
            print(f"{f['file']}: {f['connections']} connections, company/position columns: "
                  f"{'yes' if f['has_company_and_position'] else 'NO'}")
        print(f"after merge: {obj['connections_after_merge']}, with title or company: {obj['with_title_or_company']}")
        if "connected_range" in obj:
            print(f"connected between {obj['connected_range'][0]} and {obj['connected_range'][1]}")
        print(f"owner-like titles: {obj['owner_like_titles']}")
        print("top companies: " + ", ".join(f"{c} ({n})" for c, n in obj["top_companies"]))
        print("top title words: " + ", ".join(f"{w} ({n})" for w, n in obj["top_title_words"]))
        print(f"mode: {obj['mode_hint']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("files", nargs="+", help="Connections.csv (newest last is fine; order does not matter)")
        p.add_argument("--json", action="store_true", help="JSON output")
        p.add_argument("--limit", type=int, default=200)
        p.add_argument("--top", type=int, default=15)
        p.add_argument("--exclude", default="", help="companies/words to leave out, e.g. your current employer")

    p = sub.add_parser("inspect")
    common(p)
    p = sub.add_parser("roles")
    common(p)
    p.add_argument("--terms", default="", help="target job titles, comma separated (3 points)")
    p.add_argument("--adjacent", default="", help="nearby titles or keywords (1 point)")
    p.add_argument("--companies", default="", help="target companies (2 points)")
    p = sub.add_parser("owners")
    common(p)
    p.add_argument("--buyers", default="", help="extra buyer titles, e.g. 'head of marketing,marketing director,cmo'")

    args = ap.parse_args(argv)
    rows, exports = load(args.files)
    {"inspect": cmd_inspect, "roles": cmd_roles, "owners": cmd_owners}[args.cmd](rows, exports, args)


if __name__ == "__main__":
    main()
