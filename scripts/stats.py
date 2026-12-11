"""Draws assets/stats.svg from your GitHub activity. Run by the Telemetry workflow."""
import datetime as dt, json, os, pathlib, random, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = json.loads((ROOT / "data" / "glyphs.json").read_text())
WHITE, MUTE, AMB, HOT, CYAN, LINE = "#fbf7f0", "#a49d94", "#ffb02e", "#ff4d1c", "#38e1ff", "#2a2622"
QUERY = """query($login:String!){user(login:$login){
  repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}
  contributionsCollection{totalCommitContributions totalPullRequestContributions
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": os.environ.get("LOGIN", "Morbius00")}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": "bearer " + os.environ["GH_TOKEN"]})
    reply = json.load(urllib.request.urlopen(req, timeout=30))
    if reply.get("errors"):
        raise SystemExit(reply["errors"])  # keep the old picture rather than draw wrong numbers
    return reply["data"]["user"]

def sample():
    """Made-up numbers, only for previewing the layout."""
    rng, today = random.Random(7), dt.date.today()
    days = [{"date": str(today - dt.timedelta(370 - i)),
             "contributionCount": rng.choice([0, 0, 1, 2, 3, 5, 8])} for i in range(371)]
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, 371, 7)]
    return {"repositories": {"totalCount": 24}, "contributionsCollection": {
        "totalCommitContributions": 640, "totalPullRequestContributions": 38,
        "contributionCalendar": {"totalContributions": sum(d["contributionCount"] for d in days), "weeks": weeks}}}

def streaks(counts):
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    tail = counts[:-1] if counts and not counts[-1] else counts  # today is not over yet
    current = 0
    for c in reversed(tail):
        if not c:
            break
        current += 1
    return current, longest

def text(x, y, s, size, fill, font="b", anchor="start", track=0):
    f = FONTS[font]
    scale = size / f["em"]
    cur, paths = 0, []
    for ch in s:
        width, d = f["g"].get(ch, f["g"]["?"])
        if d:
            paths.append(f'<path transform="translate({cur:.0f})" d="{d}"/>')
        cur += width + track / scale
    x -= {"start": 0, "middle": cur * scale / 2, "end": cur * scale}[anchor]
    return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({scale:.5f} {-scale:.5f})">{"".join(paths)}</g>'

def draw(user):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="640" viewBox="0 0 960 640">',
           '<rect width="960" height="640" fill="#000"/>',
           text(36, 92, "TELEMETRY", 76, WHITE, "d", track=2),
           f'<rect x="36" y="112" width="888" height="3" fill="{HOT}"/>']
    if user:
        col = user["contributionsCollection"]
        weeks = col["contributionCalendar"]["weeks"]
        counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
        current, longest = streaks(counts)
        big = [f'{col["contributionCalendar"]["totalContributions"]:,}', str(current), str(longest),
               f'{col["totalCommitContributions"]:,}']
        small = f'{col["totalPullRequestContributions"]} pull requests and {user["repositories"]["totalCount"]} public repositories'
        out.append(text(924, 90, "last 12 months, updated " + dt.date.today().strftime("%d %b %Y"), 19, MUTE, anchor="end"))
    else:
        weeks, big, small = [], ["--"] * 4, "Run the Telemetry workflow once to fill this in."
        out.append(text(924, 90, "waiting for the first update", 19, MUTE, anchor="end"))
    for i, (value, label, colour) in enumerate(zip(big, ["contributions", "day current streak", "day longest streak", "commits"],
                                                   [WHITE, HOT, AMB, CYAN])):
        x = 147 + i * 222
        out += [text(x, 218, value, 82, colour, "d", "middle"), text(x, 252, label, 18, MUTE, anchor="middle")]
    out.append(text(480, 294, small, 18, WHITE, anchor="middle"))
    if weeks:
        totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
        top, step = max(totals) or 1, 888 / max(len(totals) - 1, 1)
        pts = " L".join(f"{36 + i * step:.1f} {440 - v / top * 112:.1f}" for i, v in enumerate(totals))
        out += [f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{HOT}" stop-opacity=".55"/><stop offset="1" stop-color="{HOT}" stop-opacity="0"/></linearGradient>',
                f'<path d="M36 440 L{pts} L924 440Z" fill="url(#g)"/>',
                f'<path d="M{pts}" fill="none" stroke="{AMB}" stroke-width="3" stroke-linejoin="round" pathLength="100" stroke-dasharray="100">'
                '<animate attributeName="stroke-dashoffset" values="100;0;0" keyTimes="0;.4;1" dur="8s" repeatCount="indefinite"/></path>',
                text(36, 466, "contributions per week", 15, MUTE)]
        cell = 888 / len(weeks)
        for i, w in enumerate(weeks):
            for d in w["contributionDays"]:
                day = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
                n = d["contributionCount"]
                colour = LINE if not n else "#7a2410" if n < 3 else HOT if n < 6 else AMB
                out.append(f'<rect x="{36 + i * cell:.1f}" y="{486 + day * 18}" width="{cell - 3:.1f}" height="14" fill="{colour}"/>')
    out.append("</svg>")
    (ROOT / "assets" / "stats.svg").write_text("".join(out))

if __name__ == "__main__":
    mode = os.environ.get("MODE", "")
    draw(None if mode == "empty" else sample() if mode == "sample" else fetch())
