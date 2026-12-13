#!/usr/bin/env python3
"""Generate the static CRT-style SVGs for the profile README.

    python scripts/make_assets.py

Writes assets/header.svg, the project cards, architecture.svg, toolbox.svg, whoami.svg and footer.svg.
Edit the text constants below and rerun. Live numbers come from build_cards.py in CI.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from arch import architecture
from crt import BRIGHT, GREEN, REC, cycler, doc, esc, rain, typed, window

OUT = Path(__file__).resolve().parent.parent / "assets"

NAME = "VIDHU SINHA"
ROLE = "> lead ai engineer @ altiusoft · llm agents · speech ai"
BOOT = [
    ("vidhu@casii:~$ ./boot --profile", "bright"),
    ("[ OK ] whisper-hinglish.mlmodelc loaded", ""),
    ("[ OK ] secure enclave: yesterday sealed", ""),
    ("[ OK ] llm agents online: docs · ocr · rag", ""),
    ("[ OK ] altiusoft: clarion · eklavya · talent-ai", ""),
]
NOW = [
    "leading AI at Altiusoft",
    "shipping Clarion, Eklavya and Talent AI",
    "building LLM agents that read documents",
    "shipping on-device Hinglish speech AI",
    "wiring OCR + RAG into real pipelines",
    "building Oriel, a Mac browser with a private AI",
    "drawing system designs that survive prod",
    "automating anything I do twice",
]
METERS = [("llm agents", 86), ("on-device ml", 72), ("system design", 74), ("rust (learning)", 31), ("coffee", 100)]

ORIEL = {
    "title": "~/products/oriel — mac browser · proprietary",
    "name": "ORIEL",
    "tag": "[ macOS · proprietary ]",
    "desc": "A Mac browser whose AI sidebar reads your tabs on-device. Mail and bank tabs stay private.",
    "points": [
        "Rust core + Tauri chrome; tabs are bare WKWebViews with no app bridge",
        "Apple Foundation Models on-device; Private Cloud Compute opt-in",
        "long pages read in parts and merged, never silently cut off",
        "saved passwords in the Keychain, unlocked with Touch ID",
    ],
    "chips": ["rust", "tauri", "wry", "webkit", "swift", "foundation-models", "keychain"],
    "answer": ["reading part 1 of 2…", "reading part 2 of 2…", "• tokio: async runtime", "• axum: web framework",
               "• axum runs on tokio", "• mail tab: skipped"],
}

CASII = {
    "title": "~/projects/casii — all-day recorder · iOS",
    "name": "CASII",
    "tag": "[ iOS · 100% on-device ]",
    "desc": "An iPhone app that listens all day, transcribes Hinglish on-device, and turns spoken promises into reminders.",
    "points": [
        "fine-tuned Hinglish Whisper via WhisperKit, Apple Speech fallback",
        "speaker labels with pyannote models on Core ML",
        "promises → reminders + daily summaries with FoundationModels",
        "every finished day sealed: Secure Enclave + recovery key",
    ],
    "chips": ["swift", "swiftui", "whisperkit", "core-ml", "foundation-models", "sqlite", "secure-enclave"],
    "log": [
        ("capture", "16 kHz mono · VAD gate"),
        ("whisper", "“kal tak bhej dunga”"),
        ("speakers", "you"),
        ("promise", "send it · tomorrow"),
        ("reminder", "scheduled ✓"),
        ("seal", "day key → secure enclave"),
    ],
}

GREENROOM = {
    "title": "~/projects/green-room — codename basecamp",
    "name": "GREEN ROOM",
    "tag": "[ local-first · full-stack ]",
    "desc": "My interview-prep workspace: LeetCode, flashcards, system design, and an AI coach that answers from my own notes.",
    "points": [
        "LeetCode tracker with a daily gate, coding patterns, flashcards",
        "system-design notes, code runner, job tracker, TF-IDF résumé scoring",
        "AI coach with RAG, on Ollama or any OpenAI-compatible model",
    ],
    "chips": ["react", "vite", "tailwind", "fastapi", "sqlite", "ollama", "rag"],
    "status": [("daily leetcode gate", "PASSED"), ("ai coach (rag)", "ONLINE"), ("flashcards", "READY"), ("notes index", "OK")],
}

SKILLS = [
    ("languages/", ["python", "swift", "c++", "javascript", "rust (learning)"]),
    ("ai-backend/", ["llm agents", "rag", "azure doc intelligence", "fastapi", "langfuse · loki"]),
    ("apple/", ["swiftui", "core ml", "whisperkit", "foundation models", "secure enclave"]),
    ("web-tooling/", ["react · vite", "tailwind", "sqlite", "git", "github actions"]),
]


# ---- pieces ----------------------------------------------------------------------
def oscilloscope(width: int, height: int, *, seed: int = 4, period: int = 300, cls: str = "osc") -> tuple[str, str]:
    """A scrolling speech-like waveform: bursts and pauses, seamlessly looping."""
    rnd = random.Random(seed)
    mid = height / 2
    pts = []
    bursts = [(rnd.uniform(0, period), rnd.uniform(30, 90), rnd.uniform(.5, 1)) for _ in range(5)]
    for x in range(0, period + 1, 3):
        env = sum(a * math.exp(-(((x - c) % period - w / 2) / (w / 3)) ** 2) for c, w, a in bursts if 0 <= (x - c) % period <= w)
        env = min(1.0, 0.06 + env)
        y = mid + env * (height / 2 - 3) * math.sin(x * 0.9 + rnd.uniform(-.6, .6))
        pts.append((x, y))
    line = " ".join(f"{x:.0f},{y:.1f}" for x, y in pts) + " " + " ".join(f"{x + period:.0f},{y:.1f}" for x, y in pts)
    css = (f".{cls}{{position:relative;width:{width}px;height:{height}px;overflow:hidden;border:1px solid rgba(51,255,153,.25);"
           "border-radius:8px;background:repeating-linear-gradient(90deg,rgba(51,255,153,.07) 0 1px,transparent 1px 30px),"
           "repeating-linear-gradient(rgba(51,255,153,.07) 0 1px,transparent 1px 16px)}"
           f".{cls} svg{{position:absolute;left:0;top:0;animation:{cls}s 3.2s linear infinite;filter:drop-shadow(0 0 4px {GREEN})}}"
           f"@keyframes {cls}s{{to{{transform:translateX(-{period}px)}}}}")
    svg = (f'<div class="{cls}"><svg xmlns="http://www.w3.org/2000/svg" width="{2 * period}" height="{height}">'
           f'<polyline points="{line}" fill="none" stroke="{GREEN}" stroke-width="1.6"/></svg></div>')
    return css, svg


def cycling_log(name: str, rows: list[tuple[str, str]], *, step: float = 0.9, cycle: float = 9.0) -> tuple[str, str]:
    css, html = [], []
    for i, (k, v) in enumerate(rows):
        on = 100 * (0.4 + i * step) / cycle
        css.append(f"@keyframes {name}{i}{{0%,{on:.2f}%{{opacity:0}}{on + 0.5:.2f}%,92%{{opacity:1}}96%,100%{{opacity:0}}}}"
                   f".{name}{i}{{opacity:0;animation:{name}{i} {cycle}s infinite}}")
        html.append(f'<div class="{name}{i}"><span class="dim">›</span> <span class="k">{esc(k)}</span>'
                    f'<span class="bright">{esc(v)}</span></div>')
    return "".join(css), "".join(html)


def project_left(d: dict, *, start: float = 0.2) -> str:
    pts = "".join(f'<div class="pt fade" style="animation-delay:{start + 0.5 + i * 0.15:.2f}s"><span class="glow">[+]</span> {esc(p)}</div>'
                  for i, p in enumerate(d["points"]))
    chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in d["chips"])
    return (f'<div class="left">{typed("$ cat README.md", start, cls="dim")}'
            f'<div class="pname glow bright">{esc(d["name"])} <span class="tag">{esc(d["tag"])}</span></div>'
            f'<div class="desc">{esc(d["desc"])}</div>{pts}<div class="chips">{chips}</div></div>')


PROJECT_CSS = f"""
.left{{position:absolute;left:24px;top:46px;width:640px;font-size:15px;line-height:23px}}
.pname{{margin:6px 0 6px;font-size:44px;line-height:1.1;font-weight:800;letter-spacing:1px;
  text-shadow:-2px 0 rgba(255,0,90,.55),2px 0 rgba(0,220,255,.55),0 0 18px rgba(51,255,153,.7)}}
.tag{{font-size:14px;font-weight:400;letter-spacing:0;color:{GREEN};vertical-align:middle;text-shadow:0 0 6px rgba(51,255,153,.6)}}
.desc{{color:{BRIGHT};font-size:16px;line-height:24px;margin-bottom:10px;max-width:620px}}
.pt{{color:rgba(217,255,232,.88)}}
.chips{{margin-top:14px}}
.right{{position:absolute;left:700px;top:46px;width:428px;height:270px;border:1px solid rgba(51,255,153,.28);border-radius:12px;
  padding:12px 16px;background:rgba(0,20,8,.55);font-size:14px;line-height:22px}}
.k{{display:inline-block;width:92px;color:{GREEN}}}
"""


# ---- header ------------------------------------------------------------------------
def header() -> str:
    W, H = 1200, 420
    cyc_css, cyc_html = cycler("nw", NOW, start=5.3)
    osc_css, osc = oscilloscope(300, 64)
    boot = "".join(typed(t, 0.3 + i * 0.7, cls=c, per_char=0.022) for i, (t, c) in enumerate(BOOT))
    meters = "".join(
        f'<div class="m"><span>{esc(k)}</span><div class="mb"><i style="width:{v}%;animation-delay:{0.4 + i * 0.25:.2f}s"></i></div></div>'
        for i, (k, v) in enumerate(METERS))
    css = cyc_css + osc_css + f"""
.body{{padding:10px 22px;font-size:16px;line-height:24px;text-shadow:0 0 6px rgba(51,255,153,.6)}}
.big{{margin:8px 0 2px;font-size:72px;line-height:1.02;font-weight:800;letter-spacing:-1px;color:{BRIGHT};opacity:0;
  text-shadow:-3px 0 rgba(255,0,90,.75),3px 0 rgba(0,220,255,.75),0 0 26px rgba(51,255,153,.85);
  animation:on .01s 4.0s forwards,jit 2.6s 4.2s steps(1) infinite}}
@keyframes jit{{0%,90%{{transform:none;clip-path:none}}91%{{transform:translate(4px,-1px) skewX(-8deg);clip-path:inset(0 0 55% 0)}}
  93%{{transform:translate(-5px,1px);clip-path:inset(40% 0 0 0)}}95%{{transform:translate(2px,0)}}97%{{transform:none;clip-path:none}}}}
.role{{opacity:0;animation:on .01s 4.5s forwards;color:{GREEN}}}
.now{{position:relative;height:25px;opacity:0;animation:on .01s 5.1s forwards;color:{BRIGHT}}}
.now b{{font-weight:400;color:rgba(51,255,153,.6)}}
.now .slot{{position:absolute;left:8ch;top:0;right:0;height:25px}}
.cy{{border-right-color:transparent}}
.side{{padding:14px 18px;font-size:13px;line-height:20px}}
.rec{{display:flex;align-items:center;gap:8px;margin-bottom:10px;color:{BRIGHT}}}
.dot{{width:9px;height:9px;border-radius:50%;background:{REC};box-shadow:0 0 10px {REC};animation:blink 1.2s steps(1) infinite}}
.cap{{margin:12px 0 6px;color:rgba(51,255,153,.6);letter-spacing:2px;font-size:11px}}
.m{{display:grid;grid-template-columns:118px 1fr;align-items:center;gap:10px;margin:7px 0}}
.mb{{height:7px;border-radius:4px;background:rgba(51,255,153,.13);overflow:hidden}}
.mb i{{display:block;height:100%;background:{GREEN};box-shadow:0 0 10px {GREEN};transform-origin:left;
  animation:load 1.6s cubic-bezier(.2,.8,.2,1) both}}
@keyframes load{{from{{transform:scaleX(0)}}}}
"""
    left = (f'<div class="body">{boot}<div class="big">{esc(NAME)}</div>'
            f'<div class="role glow">{esc(ROLE)}</div>'
            f'<div class="now"><b>$ now: </b><span class="slot">{cyc_html}</span></div></div>')
    side = (f'<div class="side"><div class="rec"><span class="dot"></span>REC · casii is listening</div>{osc}'
            f'<div class="cap">SYSTEM LOAD</div>{meters}</div>')
    body = (rain(W, H, seed=9)
            + window(44, 40, 742, 340, "~/vidhu — zsh", left)
            + window(812, 40, 344, 340, "sysmon", side))
    return doc(W, H, f"{NAME.title()}: Lead AI Engineer at Altiusoft. LLM agents, document AI, Hinglish speech AI.", css, body)


# ---- project cards -------------------------------------------------------------------
def casii_card() -> str:
    W, H = 1200, 372
    d = CASII
    osc_css, osc = oscilloscope(394, 54, seed=12, cls="osc2")
    log_css, log = cycling_log("cl", d["log"])
    css = PROJECT_CSS + osc_css + log_css + ".right .hd{margin-bottom:8px}.right .lg{margin-top:10px}"
    right = (f'<div class="right"><div class="hd dim">$ ./pipeline --live</div>{osc}<div class="lg">{log}</div></div>')
    body = rain(W, H, seed=21, step=46, opacity=(.08, .25)) + window(20, 16, 1160, 340, d["title"], project_left(d) + right)
    return doc(W, H, "Casii (All-Day Recorder): " + d["desc"], css, body)


def oriel_card() -> str:
    W, H = 1200, 372
    d = ORIEL
    cycle, step = 10.0, 1.0
    lines_css, lines = [], []
    for i, text in enumerate(d["answer"]):
        on = 100 * (1.2 + i * step) / cycle
        lines_css.append(f"@keyframes oa{i}{{0%,{on:.2f}%{{opacity:0}}{on + 0.5:.2f}%,93%{{opacity:1}}97%,100%{{opacity:0}}}}"
                         f".oa{i}{{opacity:0;animation:oa{i} {cycle}s infinite}}")
        cls = "dim" if text.startswith("reading") else "bright"
        lines.append(f'<div class="oa{i} {cls}">{esc(text)}</div>')
    skel = "".join(f'<div class="sk" style="width:{w}%"></div>' for w in (88, 64, 92, 40, 76, 58, 84, 30, 70, 50))
    css = PROJECT_CSS + "".join(lines_css) + f"""
.bw{{margin-top:8px;height:218px;border:1px solid rgba(51,255,153,.3);border-radius:10px;overflow:hidden;background:rgba(0,10,4,.75)}}
.tb{{display:flex;align-items:center;gap:6px;height:30px;padding:0 9px;border-bottom:1px solid rgba(51,255,153,.2);font-size:11px;line-height:16px}}
.tb i{{width:8px;height:8px;border-radius:50%;background:#ff5f57;flex:none}}.tb i+i{{background:#febc2e}}.tb i+i+i{{background:#28c840;margin-right:4px}}
.t{{padding:1px 7px;border-radius:5px;color:rgba(217,255,232,.55);white-space:nowrap}}
.t.on{{background:rgba(51,255,153,.16);color:{BRIGHT}}}
.t.pv{{color:{REC};border:1px dashed rgba(255,77,109,.55)}}
.pg{{display:flex;height:187px}}
.page{{flex:1;padding:14px 12px;border-right:1px solid rgba(51,255,153,.2)}}
.sk{{height:7px;border-radius:4px;background:rgba(51,255,153,.15);margin:0 0 9px}}
.sb{{width:198px;padding:8px 10px;font-size:12px;line-height:18px}}
.pill{{display:inline-block;padding:0 7px;border-radius:9px;border:1px solid rgba(51,255,153,.45);font-size:11px;margin-bottom:7px}}
.q{{margin:0 0 6px auto;width:max-content;padding:1px 8px;border-radius:8px 8px 2px 8px;background:rgba(51,255,153,.16);color:{BRIGHT}}}
"""
    right = (f'<div class="right"><div class="dim">$ oriel --sidebar</div><div class="bw">'
             f'<div class="tb"><i></i><i></i><i></i><span class="t on">tokio.rs</span><span class="t">docs.rs/axum</span>'
             f'<span class="t pv">mail · private</span></div>'
             f'<div class="pg"><div class="page">{skel}</div><div class="sb"><div class="pill">● stays on this Mac</div>'
             f'<div class="q">compare these tabs</div>{"".join(lines)}</div></div></div></div>')
    body = rain(W, H, seed=45, step=46, opacity=(.08, .25)) + window(20, 16, 1160, 340, d["title"], project_left(d) + right)
    return doc(W, H, "Oriel: " + d["desc"] + " Proprietary.", css, body)


def greenroom_card() -> str:
    W, H = 1200, 372
    d = GREENROOM
    cols, rows = 22, 6
    rnd = random.Random(31)
    cells = "".join(f'<i style="opacity:{rnd.choice([.12, .25, .45, .7, 1]):.2f};animation-delay:{(i % cols) * 0.08:.2f}s"></i>'
                    for i in range(cols * rows))
    status = "".join(
        f'<div class="st fade" style="animation-delay:{1.2 + i * 0.35:.2f}s">{esc(k)} <span class="dots"></span>'
        f'<span class="bright">[ {esc(v)} ]</span></div>' for i, (k, v) in enumerate(d["status"]))
    css = PROJECT_CSS + f"""
.heat{{display:grid;grid-template-columns:repeat({cols},1fr);gap:4px;margin:8px 0 12px}}
.heat i{{aspect-ratio:1;border-radius:3px;background:{GREEN};box-shadow:0 0 6px rgba(51,255,153,.6);animation:wave 2.6s ease-in-out infinite}}
@keyframes wave{{0%,100%{{filter:brightness(1)}}50%{{filter:brightness(1.9)}}}}
.st{{display:flex;align-items:center;gap:8px;white-space:nowrap}}
.dots{{flex:1;border-bottom:2px dotted rgba(51,255,153,.35);height:1px;margin-top:6px}}
"""
    right = f'<div class="right"><div class="dim">$ gate --today</div><div class="heat">{cells}</div>{status}</div>'
    body = rain(W, H, seed=33, step=46, opacity=(.08, .25)) + window(20, 16, 1160, 340, d["title"], project_left(d) + right)
    return doc(W, H, "Green Room (codename Basecamp): " + d["desc"], css, body)


# ---- toolbox -----------------------------------------------------------------------------
def toolbox() -> str:
    W, H = 1200, 290
    cols = []
    for i, (folder, items) in enumerate(SKILLS):
        rows = "".join(f'<div>{"└──" if j == len(items) - 1 else "├──"} <span class="bright">{esc(it)}</span></div>'
                       for j, it in enumerate(items))
        cols.append(f'<div class="tc fade" style="animation-delay:{0.6 + i * 0.3:.2f}s"><div class="glow fd">{esc(folder)}</div>{rows}</div>')
    css = """
.tb{position:absolute;left:24px;right:24px;top:46px;font-size:15px;line-height:25px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:10px}
.fd{font-weight:700;margin-bottom:4px}
.tc{color:rgba(51,255,153,.55)}
"""
    inner = f'<div class="tb">{typed("$ tree /usr/local/skills -L 2", 0.2, cls="dim")}<div class="grid">{"".join(cols)}</div></div>'
    body = rain(W, H, seed=41, step=50, opacity=(.06, .2)) + window(20, 16, 1160, 258, "~/ — skills", inner)
    return doc(W, H, "Toolbox: " + "; ".join(f"{f} {', '.join(i)}" for f, i in SKILLS), css, body)


# ---- whoami (neofetch) ---------------------------------------------------------------
LOGO = [
    "██╗   ██╗███████╗",
    "██║   ██║██╔════╝",
    "██║   ██║███████╗",
    "╚██╗ ██╔╝╚════██║",
    " ╚████╔╝ ███████║",
    "  ╚═══╝  ╚══════╝",
]
FETCH = [
    ("role", "Lead AI Engineer @ Altiusoft"),
    ("built", "Clarion · Eklavya · Talent AI, from scratch"),
    ("clarion", "meeting intelligence: transcripts → summaries, insights, action items"),
    ("focus", "LLM agents · document AI · RAG · LLM observability"),
    ("stack", "Python · FastAPI · Azure · Langfuse · Loki · Swift"),
    ("side", "Oriel: Mac browser with a private AI · Casii: Hinglish speech AI"),
    ("learning", "Rust"),
    ("habits", "automate anything twice · personal data stays on-device"),
    ("shell", "pair-programming with Claude Code"),
    ("uptime", "on GitHub since 2019"),
]


def whoami() -> str:
    W, H = 1200, 462
    logo = "".join(f'<div class="lg" style="animation-delay:{0.4 + i * 0.08:.2f}s">{esc(row)}</div>' for i, row in enumerate(LOGO))
    rows = "".join(
        f'<div class="kv fade" style="animation-delay:{1.0 + i * 0.16:.2f}s"><span class="k">{esc(k)}</span>'
        f'<span class="v">{esc(v)}</span></div>' for i, (k, v) in enumerate(FETCH))
    swatches = ["#03140a", "#0f3d22", "#148a4a", "#22cc6e", GREEN, BRIGHT, "rgba(255,0,90,.85)", "rgba(0,220,255,.85)"]
    blocks = "".join(f'<i style="background:{c}"></i>' for c in swatches)
    t_end = 1.0 + len(FETCH) * 0.16
    css = f"""
.nf{{position:absolute;left:28px;right:28px;top:44px;font-size:15px;line-height:25px}}
.art{{position:absolute;left:0;top:44px;width:300px;text-align:center}}
.lg{{white-space:pre;font-size:21px;line-height:23px;color:{GREEN};opacity:0;animation:on .01s forwards;
  text-shadow:-2px 0 rgba(255,0,90,.5),2px 0 rgba(0,220,255,.5),0 0 14px rgba(51,255,153,.8)}}
.dev{{margin-top:16px;font-size:30px;color:{BRIGHT};opacity:0;animation:on .01s 1s forwards;text-shadow:0 0 16px rgba(51,255,153,.8)}}
.devl{{font-size:11px;letter-spacing:3px;color:rgba(51,255,153,.55)}}
.info{{position:absolute;left:330px;right:0;top:40px}}
.hd{{color:{BRIGHT};font-weight:700}}.hd b{{color:{GREEN}}}
.rule{{color:rgba(51,255,153,.45);margin-bottom:2px}}
.kv{{display:grid;grid-template-columns:96px 1fr;white-space:nowrap}}
.k{{color:{GREEN};font-weight:700;text-shadow:0 0 6px rgba(51,255,153,.6)}}
.v{{color:rgba(217,255,232,.92)}}
.sw{{display:flex;gap:0;margin-top:12px;opacity:0;animation:on .01s {t_end:.2f}s forwards}}
.sw i{{width:34px;height:16px}}
"""
    inner = (f'<div class="nf">{typed("$ neofetch --user vidhu", 0.15, cls="dim")}'
             f'<div class="art">{logo}<div class="dev">विधु</div><div class="devl">VIDHU</div></div>'
             f'<div class="info"><div class="hd fade" style="animation-delay:.8s"><b>vidhu</b>@<b>altiusoft</b></div>'
             f'<div class="rule fade" style="animation-delay:.85s">{"─" * 32}</div>{rows}'
             f'<div class="sw">{blocks}</div></div></div>')
    body = rain(W, H, seed=91, step=44, opacity=(.06, .22)) + window(20, 16, 1160, H - 32, "~/ — neofetch", inner)
    alt = "whoami: Vidhu Sinha. " + ". ".join(f"{k}: {v}" for k, v in FETCH)
    return doc(W, H, alt, css, body)


# ---- footer ------------------------------------------------------------------------------
def footer() -> str:
    W, H = 1200, 120
    css = """
.ft{position:absolute;left:0;right:0;top:34px;text-align:center;font-size:16px;line-height:26px}
.ft .ln{display:inline-block}
"""
    inner = (f'<div class="ft"><div>{typed("[ connection closed by remote host ]", 0.3, cls="dim")}</div>'
             f'<div class="bright glow">thanks for listening<span class="cur"></span></div></div>')
    return doc(W, H, "Thanks for listening", css, rain(W, H, seed=51, step=34, size=13, opacity=(.08, .3)) + inner)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    files = {"header.svg": header(), "card-oriel.svg": oriel_card(), "card-casii.svg": casii_card(),
             "card-greenroom.svg": greenroom_card(), "architecture.svg": architecture(),
             "toolbox.svg": toolbox(), "whoami.svg": whoami(), "footer.svg": footer()}
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"wrote assets/{name} ({len(svg) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
