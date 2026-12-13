"""The animated system-design card: two architectures that take turns on one CRT screen.

Each diagram is inline SVG inside the card's XHTML. Boxes switch on in the order data
flows through them, glowing packets ride the edges (SMIL animateMotion), and a legend
lights up each numbered step in turn. Everything is timed against one shared cycle so
the two diagrams can hand over with a glitch. No scripts, no external fonts.
"""
from __future__ import annotations

from crt import BG, BRIGHT, GREEN, MONO, REC, doc, esc, rain, window

HALF = 15.0          # seconds each diagram is on screen
CYCLE = 2 * HALF
W, H = 1200, 620     # card
IW, IH = 1160, 556   # the SVG inside the terminal window


class Clock:
    """Keyframes for things that switch on part-way through one diagram's turn."""

    def __init__(self) -> None:
        self.css: list[str] = []
        self.made: set[str] = set()

    def _add(self, key: str, frames: str) -> str:
        if key not in self.made:
            self.made.add(key)
            self.css.append(f"@keyframes {key}{{{frames}}}.{key}{{animation:{key} {CYCLE:.0f}s linear infinite}}")
        return key

    def on(self, half: int, t: float) -> str:
        """Fades in at t seconds into diagram `half` and stays until that diagram's turn ends."""
        a = 100 * (half * HALF + t) / CYCLE
        e = 100 * (half + 1) * HALF / CYCLE
        return self._add(f"on{half}_{round(t * 100)}",
                         f"0%,{a:.2f}%{{opacity:0}}{a + 1:.2f}%,{e - .6:.2f}%{{opacity:1}}{e - .2:.2f}%,100%{{opacity:0}}")

    def lit(self, half: int, t0: float, t1: float) -> str:
        """Visible from t0 to t1 seconds into diagram `half`."""
        a, b = (100 * (half * HALF + t) / CYCLE for t in (t0, t1))
        return self._add(f"lit{half}_{round(t0 * 10)}",
                         f"0%,{a:.2f}%{{opacity:0}}{a + .4:.2f}%,{b:.2f}%{{opacity:1}}{b + .4:.2f}%,100%{{opacity:0}}")


# ---- drawing helpers ------------------------------------------------------------------
def box(x, y, w, h, title, sub="", kind="", cls="", num="") -> str:
    tx = x + 12
    out = [f'<g class="{cls}"><rect class="bx {kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>']
    if num:
        out.append(f'<text class="ix" x="{x + w - 10}" y="{y + 15}" text-anchor="end">{num}</text>')
    if sub:
        out.append(f'<text class="ti {kind}" x="{tx}" y="{y + h / 2 - 3:.0f}">{esc(title)}</text>'
                   f'<text class="su {kind}" x="{tx}" y="{y + h / 2 + 15:.0f}">{esc(sub)}</text>')
    else:
        out.append(f'<text class="ti {kind}" x="{tx}" y="{y + h / 2 + 5:.0f}">{esc(title)}</text>')
    return "".join(out) + "</g>"


def edge(d: str, kind: str = "") -> str:
    marker = {"ret": "ahw", "no": "ahr"}.get(kind, "ah")
    return f'<path class="eg {kind}" d="{d}" marker-end="url(#{marker})"/>'


def packet(path: str, dur: float, begin: float, kind: str = "", fade: bool = False) -> str:
    fx = (f'<animate attributeName="opacity" values="1;1;0" keyTimes="0;.75;1" dur="{dur}s" '
          f'begin="{begin}s" repeatCount="indefinite"/>') if fade else ""
    return (f'<g class="pk {kind}"><circle class="ph" r="8.5"/><circle class="pc" r="4"/>'
            f'<animateMotion path="{path}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>{fx}</g>')


def badge(x, y, n) -> str:
    return f'<g class="nm"><circle cx="{x}" cy="{y}" r="9.5"/><text x="{x}" y="{y + 4}">{n}</text></g>'


def tag(x, y, text, anchor="start") -> str:
    """Text on a background chip, so an edge can pass behind it."""
    w = len(text) * 7.3 + 10
    rx = x - 5 if anchor == "start" else x - w / 2
    tx = x if anchor == "start" else x
    return (f'<rect class="tagbg" x="{rx:.0f}" y="{y - 13}" width="{w:.0f}" height="18" rx="4"/>'
            f'<text class="tg" x="{tx}" y="{y}" text-anchor="{anchor}">{esc(text)}</text>')


def typed(x, y, text, half: int, t0: float, uid: str, cls: str = "bt") -> str:
    """Text that types itself out once per turn (SMIL, so it restarts in step with the cycle)."""
    n, cw, per = len(text), 7.6, 0.06
    start = half * HALF + t0
    end = (half + 1) * HALF - 0.05
    values = ["0"] + [f"{i * cw + 2:.1f}" for i in range(1, n + 1)] + ["0"]
    times = [0.0] + [(start + i * per) / CYCLE for i in range(1, n + 1)] + [min(end / CYCLE, 0.999)]
    return (f'<clipPath id="{uid}"><rect x="{x - 1}" y="{y - 14}" height="20" width="0">'
            f'<animate attributeName="width" dur="{CYCLE:.0f}s" repeatCount="indefinite" calcMode="discrete" '
            f'values="{";".join(values)}" keyTimes="{";".join(f"{t:.4f}" for t in times)}"/></rect></clipPath>'
            f'<text class="{cls}" x="{x}" y="{y}" clip-path="url(#{uid})">{esc(text)}</text>')


def legend(clock: Clock, half: int, steps: list[str], t0: float, step: float) -> str:
    out, x, w, gap, y = [], 24, 152, 6, 452
    for i, s in enumerate(steps):
        lit = clock.lit(half, t0 + i * step, t0 + (i + 1) * step)
        out.append(f'<rect class="lp" x="{x}" y="{y}" width="{w}" height="30" rx="15"/>'
                   f'<rect class="lh {lit}" x="{x}" y="{y}" width="{w}" height="30" rx="15"/>'
                   f'<text class="lgt" x="{x + 14}" y="{y + 20}"><tspan class="lnn">{i + 1}</tspan> {esc(s)}</text>')
        x += w + gap
    return "".join(out)


# ---- the two diagrams -----------------------------------------------------------------------
def oriel(clock: Clock) -> str:
    h = 0
    on = lambda t: clock.on(h, t)  # noqa: E731
    xs = [36, 210, 384, 558, 732]
    main = [("sidebar", "tauri webview"), ("page reader", "evaluate_script"), ("privacy gate", "mail, banks: out"),
            ("fit or split", "parts → notes"), ("llm provider", "on-device first")]
    g = [f'<text class="cmd" x="24" y="27">$ cat ~/design/oriel.arch</text>',
         f'<text class="hd {on(0)}" x="24" y="62">how Oriel answers a question about your tabs</text>',
         f'<g class="{on(.3)}"><rect class="bd" x="20" y="80" width="908" height="352" rx="14"/>'
         f'<text class="bl" x="36" y="424">▣ your mac: everything inside this line stays on the device</text></g>']
    # edges and packets sit under the boxes, so packets dive into a box and come out the other side
    eg = [edge(f"M{x + 140} 160 H{x + 172}") for x in xs[:-1]]
    eg += [edge("M106 256 V196"), edge("M280 256 V196"), edge("M802 196 V254"),
           edge("M454 256 V200", "no"), edge("M280 318 V358"), edge("M872 160 H944", "opt"), edge("M872 387 H944", "opt"),
           edge("M802 126 V100 H106 V124", "ret")]
    pk = [packet("M106 290 V160 H802 V290", 6.5, b) for b in (0, 2.2, 4.4)]
    pk += [packet("M280 290 V160", 2.4, .8), packet("M454 300 V226", 2.2, .3, "r", fade=True),
           packet("M802 100 H106", 4.2, 0, "w"), packet("M802 100 H106", 4.2, 2.1, "w")]
    g.append(f'<g class="{on(2.3)}">{"".join(eg)}{"".join(pk)}</g>')
    for i, ((t, s), x) in enumerate(zip(main, xs)):
        g.append(box(x, 128, 140, 64, t, s, cls=on(.5 + i * .3), num=f"0{i + 1}"))
    g.append(f'<g class="{on(1.9)}"><rect class="bub" x="36" y="258" width="156" height="46" rx="12"/>'
             f'<text class="dimt" x="44" y="252">you</text></g>')
    g.append(typed(48, 286, "compare these tabs", h, 2.6, "tyo"))
    g.append(f'<g class="{on(2.0)}"><rect class="bx ghost" x="218" y="266" width="140" height="58" rx="9"/>'
             f'<rect class="bx ghost" x="214" y="262" width="140" height="58" rx="9"/></g>')
    g.append(box(210, 258, 140, 58, "tabs ×n", "bare WKWebViews", cls=on(2.0)))
    g.append(box(384, 258, 140, 58, "⊘ mail tab", "private: skipped", kind="pv", cls=on(2.1)))
    g.append(f'<g class="{on(2.2)}"><text class="su" x="566" y="276">fits → one prompt</text>'
             f'<text class="su" x="566" y="295">too long → parts</text><text class="su" x="566" y="314">never cut silently</text></g>')
    g.append(box(732, 258, 140, 58, "on-device LLM", "FoundationModels", kind="ap", cls=on(2.1)))
    g.append(box(948, 128, 192, 64, "Private Cloud", "opt-in, Apple-entitled", kind="out", cls=on(2.2)))
    g.append(box(210, 362, 662, 50, "mac.swift · C ABI", "Keychain passwords · Touch ID · pasteboard · suggestion fetch", cls=on(2.2)))
    g.append(box(948, 362, 192, 50, "search engines", "suggestions only", kind="out", cls=on(2.3)))
    g.append(f'<g class="{on(2.4)}">'
             + badge(106, 226, 1) + badge(280, 226, 2) + badge(367, 146, 3) + badge(541, 146, 4)
             + badge(715, 146, 5) + badge(802, 226, 6) + badge(440, 100, 7)
             + f'<line class="x" x1="446" y1="222" x2="462" y2="238"/><line class="x" x1="462" y1="222" x2="446" y2="238"/>'
             + tag(458, 104, "streamed answer") + tag(290, 343, "sign-in forms") + tag(814, 230, "C ABI")
             + "</g>")
    g.append(f'<g class="{on(2.5)}">'
             + legend(clock, h, ["you ask", "read shared tabs", "drop private tabs", "fit or split",
                                 "pick a model", "run on-device", "stream answer"], 3.0, 1.5) + "</g>")
    g.append(f'<text class="ft {on(2.6)}" x="24" y="524">rust · tauri 2 · wry · swift over a C ABI · apple foundation models'
             ' · proprietary · 0 GPL dependencies</text>')
    return f'<g class="dA">{"".join(g)}</g>'


def casii(clock: Clock) -> str:
    h = 1
    on = lambda t: clock.on(h, t)  # noqa: E731
    xs = [36 + i * 154 for i in range(6)]
    main = [("microphone", "AVAudioEngine"), ("voice gate", "VAD · 16 kHz"), ("WhisperKit", "Hinglish · ANE"),
            ("conversation", "4-min gap"), ("speakers", "WeSpeaker+PLDA"), ("commitments", "on-device LLM")]
    g = [f'<text class="cmd" x="24" y="27">$ cat ~/design/casii.arch</text>',
         f'<text class="hd {on(0)}" x="24" y="62">how Casii turns a day of talking into reminders</text>',
         f'<g class="{on(.3)}"><rect class="bd" x="20" y="80" width="1120" height="352" rx="14"/>'
         f'<text class="bl" x="36" y="424">▣ your iPhone: no server, no cloud. the whole pipeline runs on the phone</text></g>']
    eg = [edge(f"M{x + 128} 160 H{x + 150}") for x in xs[:-1]]
    eg += [edge("M100 256 V196"), edge("M254 196 V254", "no"), edge("M870 196 V254"), edge("M934 387 H962"),
           '<path class="br" d="M344 118 V106 H934 V118"/>']
    pk = [packet("M100 290 V160 H870 V290", 7.5, b) for b in (0, 2.5, 5)]
    pk.append(packet("M254 160 V300", 2.6, 1.1, "r", fade=True))
    g.append(f'<g class="{on(2.3)}">{"".join(eg)}{"".join(pk)}</g>')
    for i, ((t, s), x) in enumerate(zip(main, xs)):
        g.append(box(x, 128, 128, 64, t, s, cls=on(.5 + i * .25), num=f"0{i + 1}"))
    g.append(f'<g class="{on(1.9)}"><rect class="bub" x="36" y="258" width="152" height="46" rx="12"/>'
             f'<text class="dimt" x="44" y="252">you, out loud</text></g>')
    g.append(typed(46, 286, "kal tak bhej dunga", h, 2.6, "tyc"))
    g.append(box(190, 258, 128, 58, "gated", "audio deleted", kind="pv", cls=on(2.0)))
    g.append(f'<g class="{on(2.1)}"><text class="su" x="352" y="276">live: base</text>'
             f'<text class="su" x="352" y="295">night: large-v3</text><text class="su" x="352" y="314">else: Apple STT</text></g>')
    g.append(f'<g class="{on(2.15)}"><text class="su" x="660" y="276">owner + enrolled</text>'
             f'<text class="su" x="660" y="295">2 matches to switch</text></g>')
    g.append(box(806, 258, 128, 58, "reminder", "confirm·dismiss", kind="ap", cls=on(2.2)))
    g.append(box(966, 128, 158, 64, "power guard", "hot? wait", cls=on(2.2)))
    g.append(box(190, 362, 744, 50, "nightly job · charging, after 2 AM",
                 "re-transcribe 7 days with the large model → daily summary → seal → delete old audio", cls=on(2.3)))
    g.append(box(966, 362, 158, 50, "Secure Enclave", "Face ID key", kind="ap", cls=on(2.35)))
    g.append(f'<g class="{on(2.4)}">'
             + badge(100, 226, 1) + badge(177, 146, 2) + badge(331, 146, 3) + badge(485, 146, 4)
             + badge(639, 146, 5) + badge(793, 146, 6) + badge(870, 226, 7)
             + tag(639, 110, "LivePipeline actor · every stage's state in SQLite", anchor="middle")
             + tag(268, 232, "too quiet") + tag(950, 356, "seal", anchor="middle") + "</g>")
    g.append(f'<g class="{on(2.5)}">'
             + legend(clock, h, ["mic, all day", "keep speech only", "Hinglish → text", "split by gaps",
                                 "who said it", "promise → LLM", "remind + seal"], 3.0, 1.5) + "</g>")
    g.append(f'<text class="ft {on(2.6)}" x="24" y="524">swift · swiftui · whisperkit · core ml · sqlite · foundation models'
             ' · secure enclave · 100% on-device</text>')
    return f'<g class="dB">{"".join(g)}</g>'


def architecture() -> str:
    clock = Clock()
    a, b = oriel(clock), casii(clock)
    p = lambda v: f"{v:.2f}%"  # noqa: E731
    mid = 50
    tabs = (f'<g class="tabs"><rect class="tb tA" x="846" y="8" width="140" height="28" rx="7"/>'
            f'<rect class="tb tB" x="994" y="8" width="140" height="28" rx="7"/>'
            f'<text class="tt" x="916" y="27" text-anchor="middle">oriel.arch</text>'
            f'<text class="tt" x="1064" y="27" text-anchor="middle">casii.arch</text>'
            f'<rect class="pr pA" x="852" y="40" width="128" height="2"/><rect class="pr pB" x="1000" y="40" width="128" height="2"/></g>')
    glitch = ('<g class="gl"><rect x="0" y="150" width="1160" height="7" fill="#ff2a6d"/>'
              '<rect x="0" y="290" width="1160" height="4" fill="#00e5ff"/><rect x="0" y="372" width="1160" height="12" fill="#33ff99"/>'
              '<rect x="0" y="470" width="1160" height="3" fill="#ff2a6d"/></g>')
    defs = ('<defs>'
            f'<marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="{GREEN}"/></marker>'
            f'<marker id="ahw" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="{BRIGHT}"/></marker>'
            f'<marker id="ahr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="{REC}"/></marker>'
            '</defs>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" class="arch" width="{IW}" height="{IH}" viewBox="0 0 {IW} {IH}">'
           f'{defs}{a}{b}{tabs}{glitch}</svg>')
    css = "".join(clock.css) + f"""
.arch{{position:absolute;left:0;top:32px}}
.arch text{{font-family:{MONO};fill:{GREEN}}}
.dA{{animation:showA {CYCLE:.0f}s linear infinite}}.dB{{opacity:0;animation:showB {CYCLE:.0f}s linear infinite}}
@keyframes showA{{0%,{p(mid - 1.4)}{{opacity:1}}{p(mid - .4)},{p(100 - .6)}{{opacity:0}}100%{{opacity:1}}}}
@keyframes showB{{0%,{p(mid - .4)}{{opacity:0}}{p(mid + .4)},{p(100 - 1.4)}{{opacity:1}}{p(100 - .4)},100%{{opacity:0}}}}
.gl{{opacity:0;animation:gl {CYCLE:.0f}s linear infinite;mix-blend-mode:screen}}
@keyframes gl{{0%,{p(mid - 1.2)}{{opacity:0;transform:none}}{p(mid - 1)}{{opacity:.55;transform:translateX(14px)}}
  {p(mid - .6)}{{opacity:.3;transform:translateX(-10px) scaleY(2)}}{p(mid - .2)}{{opacity:.5;transform:translateX(6px)}}{p(mid + .2)},{p(100 - 1.2)}{{opacity:0;transform:none}}
  {p(100 - 1)}{{opacity:.55;transform:translateX(-14px)}}{p(100 - .6)}{{opacity:.3;transform:translateX(10px) scaleY(2)}}{p(100 - .2)}{{opacity:.5}}100%{{opacity:0}}}}
.tb{{fill:rgba(0,20,8,.8);stroke:rgba(51,255,153,.3)}}
.tA{{animation:tA {CYCLE:.0f}s steps(1) infinite}}.tB{{animation:tB {CYCLE:.0f}s steps(1) infinite}}
@keyframes tA{{0%{{fill:rgba(51,255,153,.2);stroke:{GREEN}}}50%,100%{{fill:rgba(0,20,8,.8);stroke:rgba(51,255,153,.3)}}}}
@keyframes tB{{0%{{fill:rgba(0,20,8,.8);stroke:rgba(51,255,153,.3)}}50%,100%{{fill:rgba(51,255,153,.2);stroke:{GREEN}}}}}
.arch .tt{{font-size:13px;fill:{BRIGHT}}}
.pr{{fill:{GREEN};transform-box:fill-box;transform-origin:left;transform:scaleX(0)}}
.pA{{animation:pA {CYCLE:.0f}s linear infinite}}.pB{{animation:pB {CYCLE:.0f}s linear infinite}}
@keyframes pA{{0%{{transform:scaleX(0)}}{p(mid - .1)}{{transform:scaleX(1)}}{p(mid)},100%{{transform:scaleX(0)}}}}
@keyframes pB{{0%,{p(mid)}{{transform:scaleX(0)}}{p(100 - .1)}{{transform:scaleX(1)}}100%{{transform:scaleX(0)}}}}
.arch .cmd{{font-size:14px;fill:rgba(51,255,153,.6)}}
.arch .hd{{font-size:18px;font-weight:700;fill:{BRIGHT}}}
.bd{{fill:rgba(51,255,153,.025);stroke:rgba(51,255,153,.38);stroke-dasharray:3 6;stroke-width:1.2}}
.arch .bl{{font-size:12px;fill:rgba(51,255,153,.62)}}
.bx{{fill:rgba(0,22,9,.94);stroke:rgba(51,255,153,.62);stroke-width:1.2}}
.bx.pv{{fill:rgba(32,0,9,.9);stroke:rgba(255,77,109,.8)}}
.bx.ap{{stroke:{BRIGHT};stroke-width:1.6}}
.bx.out{{stroke-dasharray:6 5;fill:rgba(0,14,6,.85)}}
.bx.ghost{{fill:rgba(0,22,9,.6);stroke:rgba(51,255,153,.3)}}
.arch .ti{{font-size:15px;font-weight:700;fill:{BRIGHT}}}
.arch .su{{font-size:12.5px;fill:rgba(51,255,153,.8)}}
.arch .ti.pv,.arch .su.pv{{fill:{REC}}}
.arch .ix{{font-size:10px;fill:rgba(51,255,153,.45)}}
.eg{{fill:none;stroke:rgba(51,255,153,.75);stroke-width:1.6;stroke-dasharray:5 6;animation:dash .9s linear infinite}}
@keyframes dash{{to{{stroke-dashoffset:-11}}}}
.eg.ret{{stroke:{BRIGHT}}}.eg.no{{stroke:{REC}}}.eg.opt{{stroke:rgba(51,255,153,.45)}}
.br{{fill:none;stroke:rgba(51,255,153,.5);stroke-width:1.2}}
.pk .ph{{fill:rgba(51,255,153,.3)}}.pk .pc{{fill:{BRIGHT}}}
.pk.r .ph{{fill:rgba(255,77,109,.32)}}.pk.r .pc{{fill:{REC}}}
.pk.w .ph{{fill:rgba(217,255,232,.3)}}.pk.w .pc{{fill:#fff}}
.nm circle{{fill:{BG};stroke:{GREEN};stroke-width:1.3}}
.arch .nm text{{font-size:11px;font-weight:700;fill:{BRIGHT};text-anchor:middle}}
.x{{stroke:{REC};stroke-width:2.6;stroke-linecap:round}}
.tagbg{{fill:{BG}}}.arch .tg{{font-size:12px;fill:rgba(217,255,232,.85)}}
.bub{{fill:rgba(51,255,153,.13);stroke:rgba(51,255,153,.55)}}
.arch .bt{{font-size:13px;fill:{BRIGHT}}}.arch .dimt{{font-size:11px;fill:rgba(51,255,153,.55)}}
.lp{{fill:rgba(0,20,8,.85);stroke:rgba(51,255,153,.28)}}
.lh{{fill:rgba(51,255,153,.22);stroke:{GREEN};stroke-width:1.4}}
.arch .lgt{{font-size:12.5px;fill:rgba(217,255,232,.9)}}.arch .lnn{{font-weight:700;fill:{GREEN}}}
.arch .ft{{font-size:12.5px;fill:rgba(51,255,153,.55)}}
@media (prefers-reduced-motion:reduce){{.eg,.gl{{animation:none}}}}
"""
    body = rain(W, H, seed=57, step=48, opacity=(.05, .16)) + window(20, 16, IW, H - 32, "~/design — system architecture", svg)
    title = ("System design. Oriel: a question goes from the sidebar to the page reader, through a privacy gate "
             "that keeps mail and bank tabs out, is split into parts if too long, and runs on Apple's on-device "
             "model; the answer streams back. Casii: microphone, voice gate, WhisperKit Hinglish transcription, "
             "conversations, speakers, commitments to reminders, and a nightly job that seals each day with the Secure Enclave.")
    return doc(W, H, title, css, body)
