#!/usr/bin/env python3
"""Build the live CRT-style profile cards and refresh the README's auto-updated section.

Runs in GitHub Actions every 6 hours (see .github/workflows/profile.yml). Locally:

    GITHUB_TOKEN=$(gh auth token) python scripts/build_cards.py --user Vidhu3110

Writes dist/stats.svg, dist/languages.svg and dist/dsa.svg, and rewrites the block between
<!-- DSA:START --> and <!-- DSA:END --> in README.md. Standard library only.

With the default Actions token only public repos count toward languages. Add a fine-grained
token with read access to your repos as the PROFILE_TOKEN secret to include private ones
(only totals are shown, never private repo names).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import traceback
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from crt import BRIGHT, GREEN, ascii_bar, doc, esc, rain, typed, window

API = "https://api.github.com"
SKIP_LANGS = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "CMake", "Makefile", "Batchfile",
              "Dockerfile", "Shell", "PowerShell", "Procfile"}
WEEKDAYS = ["Sundays", "Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays"]
SUBMISSION = re.compile(r"^Add:\s*(?P<slug>[a-z0-9-]+)\s*-\s*submission-\d+", re.I)
LANG_NAMES = {"cpp": "C++", "py": "Python", "java": "Java", "js": "JavaScript", "ts": "TypeScript",
              "go": "Go", "rs": "Rust", "swift": "Swift", "kt": "Kotlin", "c": "C", "cs": "C#"}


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


# ---- DSA card + README block -------------------------------------------------------
def dsa_data(user: str, repo: str, token: str) -> dict:
    branch = request(f"/repos/{user}/{repo}", token)["default_branch"]
    tree = request(f"/repos/{user}/{repo}/git/trees/{branch}?recursive=1", token)["tree"]
    subs = [t["path"] for t in tree if t["type"] == "blob" and "/submission-" in t["path"]]
    problem_dirs = {p.rsplit("/", 1)[0] for p in subs}

    first_seen: dict[str, dt.date] = {}
    last_seen: dict[str, dt.date] = {}
    for page in range(1, 21):
        commits = request(f"/repos/{user}/{repo}/commits?per_page=100&page={page}", token)
        if not commits:
            break
        for c in commits:
            m = SUBMISSION.match(c["commit"]["message"])
            if m:
                when = dt.date.fromisoformat(c["commit"]["author"]["date"][:10])
                first_seen[m["slug"]] = min(first_seen.get(m["slug"], when), when)
                last_seen[m["slug"]] = max(last_seen.get(m["slug"], when), when)

    dir_for = {d.rsplit("/", 1)[-1]: d for d in problem_dirs}
    latest = sorted(last_seen.items(), key=lambda kv: kv[1], reverse=True)[:5]
    return {"branch": branch, "problems": len(problem_dirs), "submissions": len(subs),
            "langs": Counter(p.rsplit(".", 1)[-1] for p in subs), "first_seen": first_seen,
            "latest": [(slug, when, dir_for.get(slug)) for slug, when in latest]}


def pretty(slug: str) -> str:
    small = {"a", "an", "of", "in", "the", "and", "to", "from", "on"}
    return " ".join(w.upper() if w in {"ii", "iii", "bst", "lru"} else (w if i and w in small else w.capitalize())
                    for i, w in enumerate(slug.split("-")))


def dsa_card(d: dict) -> str:
    W, H = 1200, 300
    t = today()
    months, (y, m) = [], (t.year, t.month)
    for _ in range(12):
        months.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    months.reverse()
    per_month = Counter((d0.year, d0.month) for d0 in d["first_seen"].values())
    counts = [per_month.get(k, 0) for k in months]
    peak = max(counts) or 1
    cols = "".join(
        f'<div class="mc"><span class="n">{n or ""}</span><i class="grow" style="height:{max(3, 100 * n / peak):.0f}%;'
        f'opacity:{1 if n else .15};animation-delay:{0.5 + i * 0.07:.2f}s"></i>'
        f'<span class="mo">{dt.date(yy, mm, 1).strftime("%b")[0]}</span></div>'
        for i, ((yy, mm), n) in enumerate(zip(months, counts)))
    log = "".join(
        f'<div class="lg fade" style="animation-delay:{0.8 + i * 0.2:.2f}s;opacity:0"><span class="dim">{fmt_date(when):>6}</span> '
        f'<span class="bright">{esc(slug if len(slug) <= 30 else slug[:29] + "…")}</span></div>'
        for i, (slug, when, _) in enumerate(d["latest"]))
    langs = ", ".join(LANG_NAMES.get(k, k) for k, _ in d["langs"].most_common(3))
    css = CARD_CSS + f"""
.a{{position:absolute;left:24px;top:44px;width:300px}}
.big{{font-size:96px;line-height:1;margin:6px 0 2px}}
.b{{position:absolute;left:360px;top:44px;width:400px;height:200px}}
.chart{{display:flex;gap:10px;height:150px;margin-top:8px}}
.mc{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end}}
.mc i{{width:100%;background:{GREEN};border-radius:3px;box-shadow:0 0 10px rgba(51,255,153,.55)}}
.mc .n{{font-size:11px;color:{BRIGHT};margin-bottom:4px}}.mc .mo{{font-size:11px;color:rgba(51,255,153,.55);margin-top:6px}}
.c{{position:absolute;left:800px;top:44px;width:340px}}
.lg{{font-size:13px;line-height:27px;white-space:nowrap;border-bottom:1px dashed rgba(51,255,153,.18)}}
"""
    inner = (f'<div class="a">{typed("$ neetcode --progress", 0.2, cls="dim")}<div class="big">{d["problems"]}</div>'
             f'<div style="color:{BRIGHT}">problems solved</div><div class="dim">{d["submissions"]} accepted · {esc(langs)}</div></div>'
             f'<div class="b"><div class="dim">new problems / month</div><div class="chart">{cols}</div></div>'
             f'<div class="c">{typed("$ git log --oneline -5", 0.4, cls="dim")}{log}</div>'
             f'<div class="foot"><span>auto-synced from neetcode.io</span><span>updated {fmt_date(t)}</span></div>')
    body = rain(W, H, seed=81, step=46, opacity=(.06, .2)) + window(14, 14, W - 28, H - 28, "~/dsa — neetcode", inner)
    return doc(W, H, f"{d['problems']} NeetCode problems solved; latest: " + ", ".join(pretty(s) for s, _, _ in d["latest"]), css, body)


def readme_block(user: str, repo: str, d: dict) -> str:
    lines = []
    for slug, when, path in d["latest"]:
        url = f"https://github.com/{user}/{repo}"
        if path:
            url += f"/tree/{d['branch']}/" + urllib.parse.quote(path)
        lines.append(f"- [{pretty(slug)}]({url}) <sub>{fmt_date(when)}</sub>")
    return "\n".join(lines)


def replace_block(readme: Path, name: str, body: str) -> bool:
    text = readme.read_text(encoding="utf-8")
    pattern = re.compile(rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.S)
    if not pattern.search(text):
        print(f"README has no {name} markers; skipped", file=sys.stderr)
        return False
    new = pattern.sub(lambda m: f"{m[1]}\n{body}\n{m[3]}", text)
    if new != text:
        readme.write_text(new, encoding="utf-8")
        return True
    return False


# ---- main --------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--user", required=True)
    ap.add_argument("--dsa-repo", default="DSA")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--readme", default="README.md")
    args = ap.parse_args()

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Set GITHUB_TOKEN (or GH_TOKEN).", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    failures = 0
    try:
        data = graphql(PROFILE_QUERY, token, login=args.user)["user"]
        (out / "stats.svg").write_text(stats_card(data["contributionsCollection"]["contributionCalendar"]), encoding="utf-8")
        (out / "languages.svg").write_text(languages_card(data["repositories"]["nodes"]), encoding="utf-8")
        print("built stats.svg, languages.svg")
    except Exception:
        traceback.print_exc()
        failures += 1

    try:
        d = dsa_data(args.user, args.dsa_repo, token)
        (out / "dsa.svg").write_text(dsa_card(d), encoding="utf-8")
        changed = replace_block(Path(args.readme), "DSA", readme_block(args.user, args.dsa_repo, d))
        print(f"built dsa.svg ({d['problems']} problems); README {'updated' if changed else 'unchanged'}")
    except Exception:
        traceback.print_exc()
        failures += 1

    return 1 if failures == 2 else 0  # one card failing shouldn't stop the others from publishing


if __name__ == "__main__":
    sys.exit(main())
