"""Adds a visitor's star (if STAR_USER is set) and redraws assets/sky.svg."""
import json, os, re, hashlib, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "stars.json"
COLORS = {"gold": "#ffb02e", "ice": "#38e1ff", "violet": "#b39cff", "rose": "#ff9ec4"}
W, H, MAX_DRAWN = 960, 360, 120

stars = json.loads(DATA.read_text())
user = os.environ.get("STAR_USER", "")
if re.fullmatch(r"[A-Za-z0-9-]{1,39}", user):
    colour = os.environ.get("STAR_TITLE", "").partition(":")[2].strip().lower()
    stars = [s for s in stars if s["user"] != user]  # one star per person
    stars.append({"user": user, "color": colour if colour in COLORS else "gold"})
    DATA.write_text(json.dumps(stars, indent=1) + "\n")

def spot(name):
    d = hashlib.sha256(name.encode()).digest()
    return 50 + int.from_bytes(d[:2], "big") % (W - 100), 80 + int.from_bytes(d[2:4], "big") % (H - 130)

shown = stars[-MAX_DRAWN:]
pts = [spot(s["user"]) for s in shown]
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
       '<style>text{font-family:Consolas,Menlo,monospace}.t{animation:t 4s ease-in-out infinite}'
       '@keyframes t{50%{opacity:.35}}</style>',
       f'<rect width="{W}" height="{H}" fill="#000000"/>',
       '<text x="40" y="44" font-size="13" letter-spacing="4" fill="#ffb02e">THE VISITORS\' CONSTELLATION</text>',
       f'<text x="{W-40}" y="44" font-size="13" text-anchor="end" fill="#a49d94">{len(stars)} star(s)</text>']
if len(pts) > 1:
    line = " ".join(f"{x},{y}" for x, y in pts)
    out.append(f'<polyline points="{line}" fill="none" stroke="#38e1ff" stroke-opacity=".22"/>')
for i, (s, (x, y)) in enumerate(zip(shown, pts)):
    c = COLORS[s["color"]]
    out.append(f'<g class="t" style="animation-delay:-{i % 7 * .6:.1f}s"><circle cx="{x}" cy="{y}" r="11" fill="{c}" opacity=".18"/>'
               f'<circle cx="{x}" cy="{y}" r="3.5" fill="{c}"/></g>')
    if i >= len(shown) - 25:  # label the newest, to keep the sky readable
        out.append(f'<text x="{x}" y="{y+22}" font-size="11" text-anchor="middle" fill="#a49d94">{s["user"]}</text>')
if not stars:
    out.append(f'<text x="{W/2}" y="{H/2+20}" font-size="15" text-anchor="middle" fill="#a49d94">The sky is empty. Be the first star.</text>')
out.append("</svg>")
(ROOT / "assets" / "sky.svg").write_text("".join(out))
