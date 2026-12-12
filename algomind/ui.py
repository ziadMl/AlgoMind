"""
Look and feel of the dashboard: palette, fonts, CSS and small HTML helpers.

Palette (60 / 30 / 10):
    SAND   #F0E5DB  60%  backgrounds
    MOCHA  #474329  30%  sidebar, key cards, text
    PINK   #FC75B4  10%  accents only (call to action, chosen algorithm, rules)
"""
import base64
from html import escape
from pathlib import Path

SAND = "#F0E5DB"
SAND_LIGHT = "#F8F2EC"
SAND_DARK = "#E2D3C3"
MOCHA = "#474329"
MOCHA_SOFT = "#6E6948"
MOCHA_MUTED = "#8C8668"
PINK = "#FC75B4"

# series colors for charts: mocha family first, pink reserved for the chosen algorithm
SERIES = [MOCHA, PINK, "#B3A77A", "#C0875A", "#8C9A86", "#7A5C45"]

FONTS = ("https://fonts.googleapis.com/css2?family=Parisienne&family=Cormorant+Garamond:ital,wght@1,300;1,400;1,500;1,600"
         "&family=Playfair+Display:wght@500;600;700&family=Jost:wght@300;400;500;600&display=swap")

SERIF = "'Playfair Display', Georgia, 'Times New Roman', serif"
ITALIC = "'Cormorant Garamond', 'Playfair Display', Georgia, serif"
SCRIPT = "'Parisienne', 'Cormorant Garamond', 'Brush Script MT', cursive"
SANS = "'Jost', 'Segoe UI', system-ui, sans-serif"

_FONT_DIR = Path(__file__).parent / "assets" / "fonts"


def _font_face(family, file, weight="400"):
    path = _FONT_DIR / file
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode()
    return (f"@font-face {{ font-family:'{family}'; src:url(data:font/woff2;base64,{data}) format('woff2'); "
            f"font-weight:{weight}; font-display:swap; }}")


FONT_FACES = (_font_face("AM Script", "script.woff2") + _font_face("AM Serif", "playfair.woff2", "400 900")
              + _font_face("AM Sans", "jost.woff2", "100 900"))
SERIF = "'AM Serif', " + SERIF
SANS = "'AM Sans', " + SANS

BASE_CSS = f"""
<style>
@import url('{FONTS}');
{FONT_FACES}

.stApp {{ background: {SAND}; font-family: {SANS}; color: {MOCHA}; }}
.stApp p, .stApp li, .stApp label {{ font-family: {SANS}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"], [data-testid="stDecoration"], footer {{ display: none !important; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 4rem; max-width: 1250px; }}
h1, h2, h3 {{ font-family: {SERIF} !important; color: {MOCHA} !important; letter-spacing: -0.01em; }}

/* sidebar = mocha */
[data-testid="stSidebar"] {{ background: {MOCHA}; }}
[data-testid="stSidebar"] * {{ color: {SAND}; }}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] > div {{
    background: #57532F !important; color: {SAND} !important; border-color: #6A6540 !important; }}
[data-testid="stSidebar"] hr {{ border-color: #625D3B; }}

/* buttons */
.stButton > button, .stDownloadButton > button {{
    border-radius: 999px; font-family: {SANS}; font-weight: 500; letter-spacing: .04em;
    border: 1px solid {MOCHA}; background: transparent; color: {MOCHA}; padding: .55rem 1.4rem; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ border-color: {PINK}; color: {PINK}; }}
.stButton > button[kind="primary"] {{ background: {PINK}; border-color: {PINK}; color: #fff; }}
.stButton > button[kind="primary"]:hover {{ background: #F35FA6; color: #fff; }}
[data-testid="stSidebar"] .stButton > button {{ border-color: #8A8462; color: {SAND}; }}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {{ background: {PINK}; border-color: {PINK}; color: #fff; }}

/* expanders and inputs on sand */
[data-testid="stExpander"] details {{ background: {SAND_LIGHT}; border: 1px solid {SAND_DARK}; border-radius: 14px; }}
[data-testid="stMain"] input {{ background: {SAND_LIGHT} !important; }}

/* ---- shared components ---- */
.am-top {{ display:flex; justify-content:space-between; align-items:center;
          border-bottom: 1px solid {SAND_DARK}; padding-bottom: 1rem; margin-bottom: 1.8rem; }}
.am-mark {{ font-size:2.3rem; padding-bottom:1.1rem; }}
.am-slogan {{ font-size:.68rem; letter-spacing:.38em; text-transform:uppercase; color:{MOCHA_MUTED}; }}
.am-home {{ font-size:.78rem; letter-spacing:.14em; text-transform:uppercase; color:{MOCHA} !important;
           text-decoration:none !important; border:1px solid {MOCHA}; border-radius:999px; padding:.4rem 1rem; }}
.am-home:hover {{ border-color:{PINK}; color:{PINK} !important; }}
.am-pill {{ display:inline-block; border:1px solid {MOCHA}; border-radius:999px; padding:.3rem .9rem;
           font-size:.78rem; letter-spacing:.08em; text-transform:uppercase; }}

.am-sec {{ display:flex; align-items:baseline; gap:.9rem; margin: 2.6rem 0 1rem; }}
.am-sec .num {{ font-family:{ITALIC}; font-style:italic; color:{PINK}; font-size:1.6rem; }}
.am-sec .title {{ font-family:{SERIF}; font-size:1.65rem; color:{MOCHA}; }}
.am-sec .line {{ flex:1; height:1px; background:{SAND_DARK}; transform: translateY(-.35rem); }}

.am-grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap:.8rem; }}
.am-chip {{ background:{SAND_LIGHT}; border:1px solid {SAND_DARK}; border-radius:14px; padding:.85rem 1rem; }}
.am-chip .k {{ font-size:.68rem; letter-spacing:.16em; text-transform:uppercase; color:{MOCHA_MUTED}; }}
.am-chip .v {{ font-family:{SERIF}; font-size:1.35rem; color:{MOCHA}; margin-top:.2rem; word-break:break-word; }}
.am-note {{ font-size:.85rem; color:{MOCHA_MUTED}; margin-top:.7rem; }}

.am-decision {{ background:{MOCHA}; color:{SAND}; border-radius:22px; padding:1.8rem 2rem; position:relative; overflow:hidden; }}
.am-decision:after {{ content:""; position:absolute; right:-60px; top:-60px; width:200px; height:200px;
                     border-radius:50%; border:1px solid rgba(252,117,180,.35); }}
.am-decision .kicker {{ color:{PINK}; font-size:.72rem; letter-spacing:.32em; text-transform:uppercase; }}
.am-decision .name {{ font-family:{SERIF}; font-size:2.3rem; margin:.35rem 0 .6rem; color:{SAND}; }}
.am-decision .why {{ font-size:1.02rem; line-height:1.6; color:#E6DACB; max-width:900px; }}
.am-decision .rule {{ display:inline-block; margin-top:1rem; font-size:.75rem; letter-spacing:.12em;
                     text-transform:uppercase; border:1px solid #7C7652; border-radius:999px; padding:.25rem .8rem; color:#D9CBB9; }}

.am-tags {{ display:flex; flex-wrap:wrap; gap:.45rem; margin-top:.5rem; }}
.am-tag {{ border:1px solid {MOCHA}; border-radius:999px; padding:.25rem .8rem; font-size:.85rem; }}
.am-tag.on {{ background:{PINK}; border-color:{PINK}; color:#fff; }}
.am-skip {{ font-size:.88rem; color:{MOCHA_MUTED}; margin:.25rem 0; }}
.am-label {{ font-size:.72rem; letter-spacing:.2em; text-transform:uppercase; color:{MOCHA_MUTED}; margin-top:1.2rem; }}

.am-stats {{ display:grid; grid-template-columns: repeat(4, 1fr); gap:.8rem; }}
.am-stat {{ background:{SAND_LIGHT}; border:1px solid {SAND_DARK}; border-radius:16px; padding:1.1rem 1.2rem; }}
.am-stat .k {{ font-size:.68rem; letter-spacing:.16em; text-transform:uppercase; color:{MOCHA_MUTED}; }}
.am-stat .v {{ font-family:{SERIF}; font-size:1.6rem; margin-top:.25rem; }}
.am-stat .v.small {{ font-size:1.05rem; line-height:1.35; }}
.am-stat .s {{ font-size:.8rem; color:{MOCHA_MUTED}; }}
.am-ok {{ display:inline-block; margin-top:1rem; padding:.35rem .9rem; border-radius:999px; font-size:.88rem;
         background:#E4E0CC; color:{MOCHA}; }}
.am-ok.bad {{ background:#FBD9E8; }}
.am-out {{ background:{SAND_LIGHT}; border:1px dashed {SAND_DARK}; border-radius:14px; padding:.9rem 1.1rem;
          font-family: Consolas, 'Courier New', monospace; font-size:.85rem; margin-top:.8rem; overflow-x:auto; }}

table.am-table {{ width:100%; border-collapse:separate; border-spacing:0; background:{SAND_LIGHT};
                 border:1px solid {SAND_DARK}; border-radius:16px; overflow:hidden; font-size:.9rem; }}
.am-table th {{ text-align:left; font-weight:500; font-size:.68rem; letter-spacing:.16em; text-transform:uppercase;
               color:{SAND}; background:{MOCHA}; padding:.8rem .9rem; }}
.am-table td {{ padding:.7rem .9rem; border-top:1px solid {SAND_DARK}; }}
.am-table td.n {{ text-align:right; font-variant-numeric: tabular-nums; }}
.am-table tr.chosen td {{ background:#FDEAF3; }}
.am-table tr.chosen td:first-child {{ box-shadow: inset 4px 0 0 {PINK}; font-weight:600; }}
.am-caption {{ font-size:.82rem; color:{MOCHA_MUTED}; margin-top:.6rem; }}

.am-step {{ font-size:.72rem; letter-spacing:.24em; text-transform:uppercase; color:{MOCHA_MUTED}; margin:.2rem 0 .5rem; }}
.am-step b {{ color:{PINK}; font-weight:500; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display:none !important; }}
.am-theory b {{ font-weight:600; }}
.am-theory code {{ background:{SAND}; color:{MOCHA}; }}
</style>
"""

LOGO_CSS = f"""
<style>
/* AlgoMind wordmark: 'Algo' + 'Mind' in serif, a large faded 'rithm' (Great Vibes) BEHIND the word */
.lg {{ position:relative; display:inline-flex; align-items:baseline; line-height:1; font-family:'AM Serif', {SERIF};
      font-weight:700; color:{MOCHA}; letter-spacing:-0.035em; isolation:isolate; }}
.lg .w {{ position:relative; z-index:2; }}
.lg .join {{ position:relative; width:0; z-index:1; }}
.lg .rithm {{ position:absolute; left:50%; bottom:-.55em; transform: translateX(-50%) rotate(-6deg);
             font-family:'AM Script', {SCRIPT}; font-weight:400; font-size:2.1em; letter-spacing:0;
             color:{PINK}; opacity:.82; white-space:nowrap; pointer-events:none; }}
</style>
"""

HOME_CSS = f"""
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"], [data-testid="stHeader"] {{ display:none !important; }}
[data-testid="stMain"], [data-testid="stAppViewContainer"] {{ padding-top:0 !important; }}
[data-testid="stMainBlockContainer"] > div {{ gap:0 !important; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding: 0 !important; max-width: 100% !important; }}
.stApp {{ overflow:hidden; }}

.hm {{ height: 100vh; display:flex; flex-direction:column; align-items:center; justify-content:center;
      text-align:center; position:relative; overflow:hidden; }}

/* soft moving light behind everything */
.hm-glow {{ position:absolute; width:58vmax; height:58vmax; border-radius:50%; filter: blur(70px); opacity:.55; z-index:0; }}
.hm-glow.a {{ background: radial-gradient(circle, rgba(252,117,180,.35), transparent 62%); left:-14vmax; top:-18vmax;
             animation: drift 18s ease-in-out infinite alternate; }}
.hm-glow.b {{ background: radial-gradient(circle, rgba(71,67,41,.28), transparent 62%); right:-18vmax; bottom:-22vmax;
             animation: drift 22s ease-in-out infinite alternate-reverse; }}
@keyframes drift {{ to {{ transform: translate(8vmax, 6vmax) scale(1.08); }} }}

/* paper grain */
.hm-grain {{ position:absolute; inset:0; z-index:1; opacity:.22; mix-blend-mode:multiply; pointer-events:none;
            background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 .28 0 0 0 0 .26 0 0 0 0 .16 0 0 0 .55 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>"); }}

/* orbit: two thin rings, slowly turning, with a pink "thought" travelling on the outer one */
.hm-orbit {{ position:absolute; left:50%; top:47%; z-index:1; border-radius:50%; border:1px solid rgba(71,67,41,.13);
            transform: translate(-50%,-50%); }}
.hm-orbit.one {{ width:min(760px, 92vw); height:min(760px, 92vw); animation: spin 60s linear infinite; }}
.hm-orbit.two {{ width:min(540px, 70vw); height:min(540px, 70vw); border-style:dashed; border-color:rgba(71,67,41,.10);
                animation: spin 90s linear infinite reverse; }}
.hm-orbit.one:after {{ content:""; position:absolute; top:-5px; left:50%; width:10px; height:10px; border-radius:50%;
                      background:{PINK}; box-shadow: 0 0 18px 4px rgba(252,117,180,.55); }}
@keyframes spin {{ to {{ transform: translate(-50%,-50%) rotate(360deg); }} }}

.hm-inner {{ position:relative; z-index:3; display:flex; flex-direction:column; align-items:center; }}
.hm .lg {{ font-size: clamp(4.2rem, 11vw, 10.5rem); }}

/* entrance choreography */
.hm .lg .w.l {{ animation: inL 1.1s cubic-bezier(.2,.8,.2,1) both .15s; }}
.hm .lg .w.r {{ animation: inR 1.1s cubic-bezier(.2,.8,.2,1) both .15s; }}
@keyframes inL {{ from {{ opacity:0; transform: translateX(-.35em); filter: blur(8px); }} }}
@keyframes inR {{ from {{ opacity:0; transform: translateX(.35em);  filter: blur(8px); }} }}
.hm .lg .rithm {{ animation: write 1.9s cubic-bezier(.6,.05,.3,1) both 1.05s; }}
@keyframes write {{ from {{ clip-path: inset(-20% 100% -40% -10%); opacity:.3; }}
                   to   {{ clip-path: inset(-20% -10% -40% -10%); opacity:.82; }} }}

.hm-rule {{ height:1px; width:72px; background:{PINK}; margin: 7rem 0 1.5rem; animation: grow 1s ease both 2.6s; }}
@keyframes grow {{ from {{ width:0; opacity:0; }} }}
.hm-slogan {{ font-family:'AM Sans', {SANS}; font-size:.92rem; text-transform:uppercase; color:{MOCHA};
             letter-spacing:.6em; padding-left:.6em; animation: spread 1.6s ease both 2.8s; }}
@keyframes spread {{ from {{ letter-spacing:.1em; opacity:0; }} }}

.hm-start {{ margin-top: 2.8rem; position:relative; overflow:hidden; display:inline-flex; align-items:center; gap:.9rem;
            text-decoration:none !important; background:{MOCHA}; color:{SAND} !important; font-family:'AM Sans', {SANS};
            font-weight:500; letter-spacing:.22em; text-transform:uppercase; font-size:.86rem; padding: 1.05rem 2.4rem 1.05rem 2.7rem;
            border-radius:999px; box-shadow: 0 18px 40px -12px rgba(71,67,41,.55);
            animation: rise 1s cubic-bezier(.2,.8,.2,1) both 3.4s; transition: transform .35s, box-shadow .35s, background .35s; }}
.hm-start .arr {{ display:inline-grid; place-items:center; width:30px; height:30px; border-radius:50%; background:{PINK};
                 color:#fff; font-size:1rem; letter-spacing:0; transition: transform .35s; }}
.hm-start:before {{ content:""; position:absolute; top:0; left:-60%; width:40%; height:100%;
                   background: linear-gradient(100deg, transparent, rgba(255,255,255,.22), transparent);
                   transform: skewX(-20deg); animation: shine 3.5s ease-in-out infinite 4.5s; }}
.hm-start:hover {{ transform: translateY(-3px); box-shadow: 0 24px 48px -12px rgba(252,117,180,.55); }}
.hm-start:hover .arr {{ transform: translateX(5px); }}
@keyframes rise {{ from {{ opacity:0; transform: translateY(18px); }} }}
@keyframes shine {{ 0% {{ left:-60%; }} 35%, 100% {{ left:130%; }} }}

.hm-corner {{ position:absolute; z-index:3; font-family:'AM Sans', {SANS}; font-size:.7rem; letter-spacing:.32em;
             text-transform:uppercase; color:{MOCHA_MUTED}; animation: rise 1s ease both 3.8s; }}
.hm-corner.tl {{ top:2rem; left:2.4rem; }} .hm-corner.br {{ bottom:2rem; right:2.4rem; }}
.hm-corner .dot {{ display:inline-block; width:6px; height:6px; border-radius:50%; background:{PINK}; margin-right:.7rem;
                  vertical-align:middle; }}
@media (prefers-reduced-motion: reduce) {{ .hm * {{ animation: none !important; }} }}
</style>
"""


def logo_html():
    return ('<span class="lg"><span class="w l">Algo</span>'
            '<span class="join"><span class="rithm">rithm</span></span>'
            '<span class="w r">Mind</span></span>')


HOME_HTML = f"""
<div class="hm">
  <div class="hm-glow a"></div><div class="hm-glow b"></div><div class="hm-grain"></div>
  <div class="hm-orbit one"></div><div class="hm-orbit two"></div>
  <div class="hm-corner tl"><span class="dot"></span>AlgoMind · 2026</div>
  <div class="hm-corner br">Analyze · Decide · Prove</div>
  <div class="hm-inner">
    {logo_html()}
    <div class="hm-rule"></div>
    <div class="hm-slogan">Think Beyond Algorithm</div>
    <a class="hm-start" href="?page=start" target="_self">Start Now <span class="arr">→</span></a>
  </div>
</div>
"""


# ------------------------------------------------------------ helpers
def e(x):
    return escape(str(x))


def topbar():
    return (f'<div class="am-top"><div class="am-mark">{logo_html()}</div>'
            f'<div class="am-slogan">Think Beyond Algorithm</div>'
            f'<a class="am-home" href="?" target="_self">← Home</a></div>')


def section(num, title):
    return f'<div class="am-sec"><span class="num">{num:02d}</span><span class="title">{e(title)}</span><span class="line"></span></div>'


def chips(pairs):
    cells = "".join(f'<div class="am-chip"><div class="k">{e(k)}</div><div class="v">{e(v)}</div></div>' for k, v in pairs)
    return f'<div class="am-grid">{cells}</div>'


def decision_card(name, reason, rule):
    return (f'<div class="am-decision"><div class="kicker">Chosen algorithm</div>'
            f'<div class="name">{e(name)}</div><div class="why">{e(reason)}</div>'
            f'<span class="rule">rule · {e(rule)}</span></div>')


def tags(labels, chosen_label):
    return '<div class="am-tags">' + "".join(
        f'<span class="am-tag{" on" if l == chosen_label else ""}">{e(l)}</span>' for l in labels) + "</div>"


def stats(items):
    cells = "".join(f'<div class="am-stat"><div class="k">{e(k)}</div><div class="v{" small" if len(str(v)) > 14 else ""}">{e(v)}</div>'
                    f'<div class="s">{e(s)}</div></div>' for k, v, s in items)
    return f'<div class="am-stats">{cells}</div>'


def table(rows, chosen_index, numeric):
    if not rows:
        return ""
    heads = list(rows[0])
    th = "".join(f"<th>{e(h)}</th>" for h in heads)
    body = ""
    for i, r in enumerate(rows):
        tds = "".join(f'<td class="{"n" if h in numeric else ""}">{e(r[h])}</td>' for h in heads)
        body += f'<tr class="{"chosen" if i == chosen_index else ""}">{tds}</tr>'
    return f'<table class="am-table"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'
