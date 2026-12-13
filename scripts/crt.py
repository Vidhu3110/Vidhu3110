"""CRT phosphor design system shared by every SVG on the profile.

Each SVG wraps real HTML + CSS in a <foreignObject>. GitHub serves README SVGs as images,
which keeps CSS animations, 3D transforms, gradients and blend modes but drops scripts and
external fonts, so everything here is pure CSS keyframes and system fonts.
"""
from __future__ import annotations

import random
from xml.sax.saxutils import escape

BG = "#010402"
GREEN = "#33ff99"
BRIGHT = "#d9ffe8"
DIM = "rgba(51,255,153,.5)"
FAINT = "rgba(51,255,153,.16)"
PANEL = "rgba(0,12,5,.9)"
REC = "#ff4d6d"
MONO = "'JetBrains Mono','SF Mono',Menlo,Consolas,'DejaVu Sans Mono','Liberation Mono',monospace"

GLYPHS = ("अआइईउऊएऐओऔकखगघचछज"
          "झटठडढतथदधनपफबभमयर"
          "लवशसह०१२३४५६७८९01")


def esc(text: str) -> str:
    return escape(str(text), {'"': "&quot;"})


def base_css(w: int, h: int) -> str:
    return f"""
.s{{position:relative;width:{w}px;height:{h}px;overflow:hidden;border-radius:22px;background:{BG};font-family:{MONO};color:{GREEN};
  box-sizing:border-box}}
.s *{{box-sizing:border-box}}
.glow{{text-shadow:0 0 6px rgba(51,255,153,.75),0 0 18px rgba(51,255,153,.25)}}
.bright{{color:{BRIGHT}}}.dim{{color:{DIM}}}.rec{{color:{REC}}}
.term{{position:absolute;border-radius:16px;background:{PANEL};border:1px solid rgba(51,255,153,.42);
  box-shadow:0 0 44px rgba(0,255,120,.18),inset 0 0 80px rgba(0,0,0,.85);overflow:hidden}}
.bar{{height:32px;display:flex;align-items:center;gap:8px;padding:0 14px;border-bottom:1px solid rgba(51,255,153,.18);
  color:rgba(51,255,153,.55);font-size:12px;white-space:nowrap}}
.bar i{{width:10px;height:10px;border-radius:50%;background:#ff5f57;flex:none}}.bar i+i{{background:#febc2e}}
.bar i+i+i{{background:#28c840;margin-right:8px}}
.cur{{display:inline-block;width:.6em;height:1.05em;background:{GREEN};vertical-align:-.18em;margin-left:2px;
  box-shadow:0 0 8px {GREEN};animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.chip{{display:inline-block;margin:0 8px 8px 0;padding:3px 9px;border:1px solid rgba(51,255,153,.35);border-radius:6px;
  font-size:12px;color:{BRIGHT};background:rgba(51,255,153,.06)}}
.col{{position:absolute;top:0;color:#1dff7a;text-shadow:0 0 8px #00ff66;animation:fall linear infinite;white-space:nowrap;
  -webkit-mask-image:linear-gradient(transparent,#000 75%);mask-image:linear-gradient(transparent,#000 75%)}}
@keyframes fall{{from{{transform:translateY(-110%)}}to{{transform:translateY({h + 40}px)}}}}
.ln{{white-space:nowrap;overflow:hidden;width:0;animation-name:type;animation-fill-mode:forwards}}
@keyframes type{{to{{width:var(--w)}}}}
.fade{{opacity:0;animation:on .01s forwards}}
@keyframes on{{to{{opacity:1}}}}
.crt{{position:absolute;inset:0;pointer-events:none;border-radius:22px;
  background:repeating-linear-gradient(rgba(0,0,0,0) 0 2px,rgba(0,0,0,.32) 2px 3px),
  radial-gradient(ellipse at center,transparent 58%,rgba(0,0,0,.72) 100%);animation:flick 5s infinite}}
@keyframes flick{{0%,100%{{opacity:1}}46%{{opacity:.86}}47%{{opacity:1}}73%{{opacity:.92}}}}
.roll{{position:absolute;left:0;right:0;top:0;height:110px;pointer-events:none;
  background:linear-gradient(transparent,rgba(51,255,153,.055),transparent);animation:roll 7s linear infinite}}
@keyframes roll{{from{{transform:translateY(-110px)}}to{{transform:translateY({h}px)}}}}
@media (prefers-reduced-motion:reduce){{.col,.roll,.crt{{animation:none}}}}
"""


def doc(w: int, h: int, title: str, css: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
            f'<title>{esc(title)}</title><foreignObject x="0" y="0" width="{w}" height="{h}">'
            f'<div xmlns="http://www.w3.org/1999/xhtml" class="s"><style>{base_css(w, h)}{css}</style>{body}'
            '<div class="roll"></div><div class="crt"></div></div></foreignObject></svg>')


def window(x: int, y: int, w: int, h: int, title: str, inner: str, cls: str = "") -> str:
    return (f'<div class="term {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
            f'<div class="bar"><i></i><i></i><i></i>{esc(title)}</div>{inner}</div>')


def rain(w: int, h: int, *, step: int = 30, size: int = 16, seed: int = 9, opacity=(.3, .85), x0: int = 0) -> str:
    rnd = random.Random(seed)
    out = []
    for i in range((w - x0) // step + 1):
        chars = "<br/>".join(rnd.choice(GLYPHS) for _ in range(rnd.randint(8, 22)))
        out.append(f'<div class="col" style="left:{x0 + i * step + rnd.randint(0, 8)}px;font-size:{size}px;line-height:{size + 2}px;'
                   f'animation-duration:{rnd.uniform(4, 9):.1f}s;animation-delay:-{rnd.uniform(0, 9):.1f}s;'
                   f'opacity:{rnd.uniform(*opacity):.2f}">{chars}</div>')
    return "".join(out)


def typed(text: str, delay: float, *, cls: str = "", per_char: float = 0.03, html: str | None = None) -> str:
    """A line that types itself once, starting after `delay` seconds."""
    n = max(1, len(text))
    return (f'<div class="ln {cls}" style="--w:{n + 1}ch;animation-delay:{delay:.2f}s;animation-duration:{n * per_char:.2f}s;'
            f'animation-timing-function:steps({n})">{html if html is not None else esc(text)}</div>')


def cycler(name: str, phrases: list[str], *, start: float = 0.0, type_dt: float = 0.05, hold: float = 2.2,
           erase_dt: float = 0.02, gap: float = 0.4) -> tuple[str, str]:
    """Phrases typed, held and erased in turn, forever. Returns (css, html) for one stacked line."""
    spans, t = [], 0.0
    for p in phrases:
        a, b = t, t + len(p) * type_dt
        c = b + hold
        d = c + len(p) * erase_dt
        spans.append((p, a, b, c, d))
        t = d + gap
    total = t
    css, html = [], []
    for i, (p, a, b, c, d) in enumerate(spans):
        n = len(p)
        pc = lambda v: f"{100 * v / total:.3f}%"  # noqa: E731
        css.append(
            f"@keyframes {name}{i}{{0%{{width:0;border-color:transparent;animation-timing-function:steps(1,end)}}"
            f"{pc(a)}{{width:0;border-color:{GREEN};animation-timing-function:steps({n})}}"
            f"{pc(b)}{{width:{n}ch}}{pc(c)}{{width:{n}ch;animation-timing-function:steps({n})}}"
            f"{pc(d)}{{width:0;border-color:{GREEN}}}{pc(min(d + 0.01, total))}{{border-color:transparent}}100%{{width:0;border-color:transparent}}}}"
            f".{name}{i}{{animation:{name}{i} {total:.2f}s {start:.2f}s infinite}}"
        )
        html.append(f'<span class="cy {name}{i}">{esc(p)}</span>')
    css.append(".cy{position:absolute;left:0;top:0;white-space:nowrap;overflow:hidden;width:0;box-sizing:content-box;"
               f"border-right:.55em solid transparent;box-shadow:none}}")
    return "".join(css), "".join(html)


def ascii_bar(frac: float, cells: int = 20) -> str:
    full = round(max(0.0, min(1.0, frac)) * cells)
    return "█" * full + "░" * (cells - full)
