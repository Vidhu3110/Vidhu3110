#!/usr/bin/env python3
"""Build the live CRT-style profile cards.

Runs in GitHub Actions every 6 hours (see .github/workflows/profile.yml). Locally:

    GITHUB_TOKEN=$(gh auth token) python scripts/build_cards.py --user Vidhu3110

Writes dist/stats.svg and dist/languages.svg. Standard library only.

With the default Actions token only public repos count toward languages. Add a fine-grained
token with read access to your repos as the PROFILE_TOKEN secret to include private ones
(only totals are shown, never private repo names).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import traceback
import urllib.request
from collections import Counter
from pathlib import Path

from crt import BRIGHT, GREEN, ascii_bar, doc, esc, rain, typed, window

API = "https://api.github.com"
SKIP_LANGS = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "CMake", "Makefile", "Batchfile",
              "Dockerfile", "Shell", "PowerShell", "Procfile"}
WEEKDAYS = ["Sundays", "Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays"]


# ---- GitHub API ----------------------------------------------------------------
def request(path: str, token: str, body: dict | None = None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"bearer {token}", "Accept": "application/vnd.github+json",
                 "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def graphql(query: str, token: str, **variables):
    res = request("/graphql", token, {"query": query, "variables": variables})
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    return res["data"]


PROFILE_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100) {
      nodes {
        isPrivate
        languages(first: 15, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}"""


# ---- helpers -------------------------------------------------------------------
def today() -> dt.date:
    return dt.datetime.now(dt.timezone.utc).date()


def fmt_date(d: dt.date) -> str:
    return f"{d.strftime('%b')} {d.day}"


def streaks(days: list[tuple[dt.date, int]]) -> tuple[int, int]:
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    current, tail = 0, list(days)
    if tail and tail[-1][1] == 0:  # today may simply not have activity yet
        tail.pop()
    for _, n in reversed(tail):
        if not n:
            break
        current += 1
    return current, longest


CARD_CSS = f"""
.in{{position:absolute;left:22px;right:22px;top:44px;font-size:14px;line-height:22px}}
.big{{font-weight:800;color:{BRIGHT};letter-spacing:-1px;
  text-shadow:-2px 0 rgba(255,0,90,.55),2px 0 rgba(0,220,255,.55),0 0 22px rgba(51,255,153,.8)}}
.foot{{position:absolute;left:22px;right:22px;bottom:12px;display:flex;justify-content:space-between;font-size:11px;color:rgba(51,255,153,.55)}}
.grow{{transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.8,.2,1) both}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
"""


# ---- stats card ----------------------------------------------------------------
def stats_card(calendar: dict) -> str:
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in calendar["weeks"] for d in w["contributionDays"]]
    days = [d for d in days if d[0] <= today()]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]
    total = calendar["totalContributions"]
    current, longest = streaks(days)
    active = sum(1 for _, n in days if n)
    best_day, best_n = max(days, key=lambda d: d[1])
    by_weekday: Counter = Counter()
    for d, n in days:
        by_weekday[(d.weekday() + 1) % 7] += n
    top_weekday = WEEKDAYS[by_weekday.most_common(1)[0][0]]

    W, H = 590, 340
    peak = max(weeks) or 1
    bars = "".join(f'<i class="grow" style="height:{max(4, 100 * n / peak):.0f}%;opacity:{0.25 + 0.75 * n / peak if n else 0.12:.2f};'
                   f'animation-delay:{0.5 + i * 0.012:.2f}s"></i>' for i, n in enumerate(weeks))
    tiles = "".join(f'<div class="tile"><b class="glow">{v}</b><span>{esc(k)}</span></div>'
                    for v, k in ((longest, "longest streak, days"), (active, "active days"),
                                 (best_n, f"best day · {fmt_date(best_day)}")))
    css = CARD_CSS + f"""
.big{{font-size:50px;line-height:1.05;margin-top:4px}}
.lbl{{color:rgba(217,255,232,.8)}}
.tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}}
.tile{{border:1px solid rgba(51,255,153,.3);border-radius:8px;padding:6px 12px;background:rgba(51,255,153,.05)}}
.tile b{{display:block;font-size:22px;line-height:28px;color:{BRIGHT}}}
.tile span{{font-size:11px;color:rgba(51,255,153,.6)}}
.weeks{{display:flex;align-items:flex-end;gap:2px;height:46px;margin-top:14px}}
.weeks i{{flex:1;background:{GREEN};border-radius:1px;box-shadow:0 0 6px rgba(51,255,153,.5)}}
"""
    inner = (f'<div class="in">{typed("$ gh stats --last-year", 0.2, cls="dim")}'
             f'<div class="big">{total:,}</div><div class="lbl">contributions · public + private</div>'
             f'<div class="tiles">{tiles}</div><div class="weeks">{bars}</div></div>'
             f'<div class="foot"><span>{f"current streak {current}d · " if current else ""}most active on {top_weekday}</span>'
             f'<span>updated {fmt_date(today())}</span></div>')
    body = rain(W, H, seed=61, step=40, opacity=(.06, .2)) + window(14, 14, W - 28, H - 28, "~/ — gh stats", inner)
    return doc(W, H, f"{total:,} contributions in the last year; current streak {current} days, longest {longest}", css, body)


# ---- languages card --------------------------------------------------------------
def languages_card(repos: list[dict]) -> str:
    sizes: Counter = Counter()
    for repo in repos:
        for e in repo["languages"]["edges"]:
            if e["node"]["name"] not in SKIP_LANGS:
                sizes[e["node"]["name"]] += e["size"]
    total = sum(sizes.values()) or 1
    top = sizes.most_common(6)
    scope = "all repos" if any(r["isPrivate"] for r in repos) else "public repos"

    W, H = 590, 340
    rows = "".join(
        f'<div class="row fade" style="animation-delay:{0.5 + i * 0.18:.2f}s;opacity:0">'
        f'<span class="nm{" bright" if i == 0 else ""}">{esc(name)}</span>'
        f'<span class="br glow">{ascii_bar(v / top[0][1], 18)}</span><span class="pc">{100 * v / total:5.1f}%</span></div>'
        for i, (name, v) in enumerate(top))
    css = CARD_CSS + """
.rows{margin-top:12px}
.row{display:grid;grid-template-columns:13ch 1fr 7ch;align-items:center;font-size:15px;line-height:33px;white-space:nowrap}
.br{letter-spacing:-1px;overflow:hidden}
.pc{text-align:right;color:rgba(217,255,232,.85)}
"""
    inner = (f'<div class="in">{typed(f"$ linguist --top 6 --by bytes --{scope.replace(" ", "-")}", 0.2, cls="dim")}'
             f'<div class="rows">{rows}</div></div>'
             f'<div class="foot"><span>{len(repos)} repos · forks + markup excluded</span><span>updated {fmt_date(today())}</span></div>')
    body = rain(W, H, seed=71, step=40, opacity=(.06, .2)) + window(14, 14, W - 28, H - 28, "~/ — linguist", inner)
    return doc(W, H, "Top languages: " + ", ".join(f"{n} {100 * v / total:.0f}%" for n, v in top), css, body)


# ---- main --------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Set GITHUB_TOKEN (or GH_TOKEN).", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    try:
        data = graphql(PROFILE_QUERY, token, login=args.user)["user"]
        (out / "stats.svg").write_text(stats_card(data["contributionsCollection"]["contributionCalendar"]), encoding="utf-8")
        (out / "languages.svg").write_text(languages_card(data["repositories"]["nodes"]), encoding="utf-8")
        print("built stats.svg, languages.svg")
    except Exception:
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
