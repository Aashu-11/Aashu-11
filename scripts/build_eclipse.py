"""Draws every live panel of the README, from real data, as plain SVG files.

  04-eclipse.svg   every day since the first contribution, as a solar corona
  04b-activity.svg months, languages and totals from GitHub
  05c-judges.svg   Codeforces and LeetCode
  09-quote.svg     a new quote each day
  01b-signal.svg   the live ticker
  10-sky.svg       one star for each visitor who opened a "star: colour" issue

The README is one tall picture. PAGE says where each panel sits in it, and every
panel draws its own window of the same backdrop, so the seams disappear.

Standard library only. Needs GITHUB_TOKEN. If a source is down, its last good
answer (scripts/last_good.json) is drawn instead, so a panel never goes blank.
"""
import colorsys
import datetime as dt
import json
import math
import os
import random
import re
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
CACHE = HERE / "last_good.json"
GLYPHS = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
USER = os.environ.get("GH_USER", "Aashu-11")
CODEFORCES, LEETCODE = "BytecodeBoss_1109", "aaayyyyuuusshh"
BG, DIM, SOFT, GOLD, LINE = "#090A10", "#B9BDCC", "#E6E3EE", "#FFC46B", "#2A2C3A"
LANGS = ["#c98500", "#e0447a", "#7a5cff", "#1f9e8a", "#3f8fe0"]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
CALM = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
QUOTES = [
    ("What I cannot create, I do not understand.", "Richard Feynman"),
    ("The best way to predict the future is to invent it.", "Alan Kay"),
    ("Simplicity is prerequisite for reliability.", "Edsger W. Dijkstra"),
    ("Any sufficiently advanced technology is indistinguishable from magic.", "Arthur C. Clarke"),
    ("Talk is cheap. Show me the code.", "Linus Torvalds"),
    ("Programs must be written for people to read, and only incidentally for machines to execute.", "Abelson and Sussman"),
    ("We can only see a short distance ahead, but we can see plenty there that needs to be done.", "Alan Turing"),
]


# ---------- drawing ----------
def width(s, size, font="r", track=0):
    return sum(GLYPHS[font][c][0] + track for c in s) * size / 1000


def text(s, x, y, size, fill="#fff", font="r", anchor="start", track=0):
    """Text drawn as outlines, so it looks the same on every device."""
    k = size / 1000
    x -= width(s, size, font, track) * {"start": 0, "middle": .5, "end": 1}[anchor]
    out = f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})" fill="{fill}">'
    pen = 0
    for c in s:
        advance, path = GLYPHS[font][c]
        if path:
            out += f'<path transform="translate({pen})" d="{path}"/>'
        pen += advance + track
    return out + "</g>"


# Panel: x, y, width, height on the page.
PAGE, _y = {}, 0
for _row in ("01-hero:750", "01b-signal:100", "02-about:760", "03-stack:1080", "03b-icons:130", "11-work:230",
             "11a-alethia:360 11b-logkrama:360", "11c-journalsense:360 11d-finnacledesk:360", "04-eclipse:1390",
             "04b-activity:1020", "05a-codeforces:600 05b-leetcode:600", "05c-judges:410", "06-achievements:420",
             "06b-badges:690", "10-sky:940", "10a-gold:180 10b-pink:180 10c-violet:180 10d-blue:180", "07a-connect:560",
             "07b-github:200 07b-leetcode:200 07b-codeforces:200 07b-linkedin:200", "08-end:300", "09-quote:580"):
    _cells = _row.split()
    for _i, _cell in enumerate(_cells):
        _name, _h = _cell.split(":")
        PAGE[_name] = (_i * 1200 // len(_cells), _y, 1200 // len(_cells), int(_h))
    _y += int(_h)
TALL = _y


def thread():
    """The line of light: (x, y, length so far), from the black hole to the horizon."""
    pts, run = [], 0
    for y in range(740, TALL - 110, 20):
        end = min(1, (TALL - 130 - y) / 900)
        x = 600 + 500 * math.sin((y - 740) / 430) * min(1, (y - 720) / 500) * max(0, end)
        if pts:
            run += math.dist((x, y), pts[-1][:2])
        pts.append((x, y, run))
    return pts


def backdrop(name, moving=True):
    X, Y, W, H = PAGE[name]
    hues = ("#7A3BFF", "#E0447A", "#2B6BFF", "#C0307A", "#14907E", "#FF8A3D")
    out = "<defs>" + "".join(f'<radialGradient id="n{i}"><stop stop-color="{c}" stop-opacity=".30"/><stop offset=".5" stop-color="{c}" stop-opacity=".11"/>'
                             f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c in enumerate(hues)) + "</defs>"
    out += f'<rect width="{W}" height="{H}" fill="{BG}"/><g transform="translate({-X} {-Y})">'
    rnd = random.Random(5)
    for i, y in enumerate(range(700, TALL - 300, 520)):
        x, rad = (rnd.uniform(-60, 380), rnd.uniform(820, 1260))[i % 2], rnd.uniform(430, 620)
        if y + rad > Y and y - rad < Y + H and x + rad > X and x - rad < X + W:
            out += f'<circle cx="{x:.0f}" cy="{y}" r="{rad:.0f}" fill="url(#n{i % len(hues)})"/>'
    dots = ""
    for _ in range(TALL // 9):
        x, y, rad, o = rnd.uniform(0, 1200), rnd.uniform(640, TALL), rnd.uniform(.6, 1.8), rnd.uniform(.2, .75)
        if X - 2 < x < X + W + 2 and Y - 2 < y < Y + H + 2:
            dots += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad:.1f}" opacity="{o:.2f}"/>'
    out += f'<g fill="#E6E3EE">{dots}</g>'
    near = [p for p in thread() if Y - 60 <= p[1] <= Y + H + 60]
    if near:
        d = "M" + "L".join(f"{x:.1f} {y}" for x, y, _ in near)
        out += f'<g fill="none" stroke-linejoin="round"><path d="{d}" stroke="#FF5C8A" stroke-width="22" opacity=".05"/>'
        out += f'<path d="{d}" stroke="#FF9A7A" stroke-width="8" opacity=".10"/><path d="{d}" stroke="#FFC46B" stroke-width="1.6" opacity=".4"/>'
        if moving:
            at = near[0][2] % 900
            out += (f'<style>@keyframes pulse{{from{{stroke-dashoffset:{at + 900:.0f}}}to{{stroke-dashoffset:{at:.0f}}}}}.pulse{{animation:pulse 7s linear infinite}}</style>'
                    f'<path class="pulse" d="{d}" stroke="#FFF3E0" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="90 810"/>')
        out += "</g>"
    return out + "</g>"


def svg(name, title, css, body):
    w, h = PAGE[name][2:]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img"><title>{title}</title>'
            f'<style>{css}{CALM}</style>{backdrop(name)}{body}</svg>')


def colour(t):
    """Gold through red and magenta to violet, then back to gold."""
    u = 1 - abs(2 * t - 1)
    r, g, b = colorsys.hls_to_rgb((0.115 - 0.40 * u) % 1, 0.66, 1)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


# ---------- data ----------
def call(url, body=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (profile-readme)", **(headers or {})})
    with urllib.request.urlopen(req, timeout=20) as res:
        return json.load(res)


def graphql(query):
    out = call("https://api.github.com/graphql", {"query": query, "variables": {"u": USER}},
               {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})
    if out.get("errors") or not out["data"]["user"]:
        raise RuntimeError(out.get("errors") or "user not found")
    return out["data"]["user"]


def github():
    me = graphql("""query($u:String!){user(login:$u){createdAt pullRequests{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST]){totalCount}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
        nodes{languages(first:20){edges{size node{name}}}}}}}""")
    today = dt.datetime.now(dt.timezone.utc).date()
    years = range(int(me["createdAt"][:4]), today.year + 1)
    parts = " ".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                     "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}" for y in years)
    days = {}
    for year in graphql("query($u:String!){user(login:$u){%s}}" % parts).values():
        for week in year["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                if d["date"] <= today.isoformat():
                    days[d["date"]] = d["contributionCount"]
    days = sorted(days.items())
    first = next(i for i, d in enumerate(days) if d[1])
    langs = {}
    for repo in me["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return {"days": days[first:], "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
            "prs": me["pullRequests"]["totalCount"], "repos": me["repositories"]["totalCount"],
            "contributed": me["repositoriesContributedTo"]["totalCount"]}


def codeforces():
    api = "https://codeforces.com/api/user."
    me = call(f"{api}info?handles={CODEFORCES}")["result"][0]
    history = call(f"{api}rating?handle={CODEFORCES}")["result"]
    return {"rating": me["rating"], "rank": me["rank"], "peak": me["maxRating"],
            "history": [h["newRating"] for h in history]}


def leetcode():
    q = ('{matchedUser(username:"%s"){submitStatsGlobal{acSubmissionNum{difficulty count}}}'
         'userContestRanking(username:"%s"){rating}}' % (LEETCODE, LEETCODE))
    d = call("https://leetcode.com/graphql", {"query": q}, {"Referer": "https://leetcode.com"})["data"]
    return {"solved": {r["difficulty"]: r["count"] for r in d["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]},
            "rating": round(d["userContestRanking"]["rating"])}


def rest(path):
    return call(f"https://api.github.com/{path}", headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})


def stars():
    """Visitors, oldest first. The issues are the guest list: delete one and its star goes out."""
    lit = {}
    for page in range(1, 21):
        batch = rest(f"repos/{USER}/{USER}/issues?state=all&sort=created&direction=asc&per_page=100&page={page}")
        for issue in batch:
            hit = re.match(r"star: ?(gold|pink|violet|blue)\s*$", issue["title"])
            who = (issue["user"] or {}).get("login", "")
            if hit and "pull_request" not in issue and re.fullmatch(r"[A-Za-z0-9-]{1,39}", who) and who != USER:
                lit[who] = hit[1]
        if len(batch) < 100:
            break
    return list(lit.items())


def latest():
    for repo in rest(f"users/{USER}/repos?sort=pushed&per_page=10"):
        if repo["name"] != USER and not repo["fork"]:
            return re.sub(r"[^ -~]", "", repo["name"]).strip("-")
    return ""


def gather():
    data = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    for name, source in (("github", github), ("codeforces", codeforces), ("leetcode", leetcode), ("stars", stars), ("latest", latest)):
        try:
            data[name] = source()
            print(f"{name}: fresh")
        except Exception as err:  # any outage at all: keep the last good answer
            print(f"{name}: using last good data ({type(err).__name__}: {err})")
            if name not in data:
                raise
    CACHE.write_text(json.dumps(data), encoding="utf-8")
    return data


def streaks(counts):
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    # Today may simply not have a commit yet, so it does not break the streak.
    tail = counts[:-1] if counts[-1] == 0 else counts
    current = 0
    for n in reversed(tail):
        if not n:
            break
        current += 1
    return current, best


# ---------- panels ----------
def eclipse(gh):
    days = gh["days"]
    counts = [n for _, n in days]
    W, H, CX, CY, R, GAP = 1200, 1390, 600, 705, 190, .10
    peak = max(counts)

    def angle(i):
        return GAP / 2 + (i + .5) / len(days) * (2 * math.pi - GAP)

    def at(a, r):
        return f"{CX + r * math.sin(a):.1f} {CY - r * math.cos(a):.1f}"

    glow = rays = ticks = labels = ""
    for i, (date, n) in enumerate(days):
        a = angle(i)
        if n:
            tip, c = R + 34 + 226 * (n / peak) ** .6, colour(i / len(days))
            glow += f'<path d="M{at(a, R)}L{at(a, tip)}" stroke="{c}"/>'
            rays += f'<path d="M{at(a - .013, R)}L{at(a, tip)}L{at(a + .013, R)}Z" fill="{c}" stroke="{c}" stroke-width="1.2"/>'
        else:
            ticks += f"M{at(a, R + 7)}L{at(a, R + 12)}"
        y, m, d = map(int, date.split("-"))
        if d == 1 and m in (1, 4, 7, 10) and 8 < i < len(days) - 8:
            x, yy = map(float, at(a, R + 300).split())
            style = ("#fff", "m", "middle") if m == 1 else (DIM, "r", "middle")
            labels += text(MONTHS[m - 1], x, yy - 2, 24, *style) + text(str(y), x, yy + 25, 24, *style)
    # The soft outer corona is the same data, averaged over a fortnight.
    edge = []
    for i in range(0, len(days), 3):
        near = counts[max(0, i - 7):i + 8]
        edge.append(at(angle(i), R + 34 + 190 * min(1, sum(near) / len(near) / 4) ** .6))
    halo = f'<path d="M{"L".join(edge)}Z" fill="url(#h)" filter="url(#b)"/>'

    now, best = streaks(counts)
    y0, m0, _ = map(int, days[0][0].split("-"))
    body = text("Every day so far", 600, 104, 78, font="x", anchor="middle", track=-22)
    body += text(f"One ray for each day since {MONTHS[m0 - 1]} {y0}. The longer, the busier.", 600, 158, 29, DIM, anchor="middle")
    body += text(f"{sum(counts):,}", CX, CY + 20, 104, "#fff", "x", "middle", -25)
    body += text("contributions", CX, CY + 66, 30, GOLD, anchor="middle")
    facts = ((sum(map(bool, counts)), "active days"), (best, "longest streak"), (now, "current streak"), (peak, "busiest day"))
    for i, (value, label) in enumerate(facts):
        x = 165 + i * 290
        body += text(f"{value:,}", x, 1305, 62, GOLD, "x", "middle", -20) + text(label, x, 1345, 27, DIM, anchor="middle")
    o = f"transform-origin:{CX}px {CY}px"
    css = (f".g{{{o};animation:g 7s ease-in-out infinite}}@keyframes g{{50%{{transform:scale(1.05);opacity:.7}}}}"
           f".w{{{o};opacity:0;animation:w 9s ease-out infinite}}@keyframes w{{0%{{transform:scale(1);opacity:.5}}100%{{transform:scale(2.3);opacity:0}}}}"
           f".d{{transform-origin:{CX}px {CY - R}px;animation:d 5s ease-in-out infinite}}@keyframes d{{50%{{transform:scale(1.25);opacity:.8}}}}")
    ring = f'<circle cx="{CX}" cy="{CY}" r="{R}"'
    dy = CY - R
    return svg("04-eclipse", "Every day of GitHub contributions as a solar corona", css, f'''
<defs><filter id="b" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="17"/></filter>
<filter id="s" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="6"/></filter>
<radialGradient id="h" gradientUnits="userSpaceOnUse" cx="{CX}" cy="{CY}" r="430"><stop offset=".42" stop-color="#FFC08A" stop-opacity=".75"/><stop offset=".62" stop-color="#E0447A" stop-opacity=".38"/><stop offset="1" stop-color="#7A3BFF" stop-opacity=".08"/></radialGradient></defs>
{halo}
{ring} class="w" fill="none" stroke="#FFC46B" stroke-width="2"/>{ring} class="w" style="animation-delay:-4.5s" fill="none" stroke="#FF5C8A" stroke-width="2"/>
<g class="g" filter="url(#b)" stroke-width="10" opacity=".95">{glow}</g><path d="{ticks}" stroke="#4A4D60" stroke-width="1.5"/>{rays}
{ring} fill="none" stroke="#FFE6C4" stroke-width="14" filter="url(#s)"/>{ring} fill="#050609" stroke="#FFF3E0" stroke-width="2.5"/>
<g class="d"><circle cx="{CX}" cy="{dy}" r="24" fill="#FFD9A0" filter="url(#s)"/><path d="M{CX - 62} {dy}Q{CX} {dy} {CX} {dy - 62}Q{CX} {dy} {CX + 62} {dy}Q{CX} {dy} {CX} {dy + 62}Q{CX} {dy} {CX - 62} {dy}Z" fill="#FFF8EC"/><circle cx="{CX}" cy="{dy}" r="8" fill="#fff"/></g>
{labels}{body}''')


def activity(gh):
    months = {}
    for date, n in gh["days"]:
        months[date[:7]] = months.get(date[:7], 0) + n
    months = list(months.items())
    body = text("Month by month", 64, 104, 52, font="x", track=-20)
    body += text("Contributions in each month", 66, 146, 27, DIM)
    X, W, BASE, TALL = 64, 1072, 440, 220
    step, top = W / len(months), max(n for _, n in months)
    peak = max(range(len(months)), key=lambda i: months[i][1])
    for i, (key, n) in enumerate(months):
        x, h, w = X + i * step, max(3, TALL * n / top), min(28, step - 8)
        r = min(4, h / 2)
        body += (f'<path d="M{x:.1f} {BASE}v{-(h - r):.1f}q0 {-r} {r} {-r}h{w - 2 * r:.1f}q{r} 0 {r} {r}v{h - r:.1f}z" fill="url(#m)"/>')
        if i == peak or (i == len(months) - 1 and abs(i - peak) > 1):
            body += text(str(n), x + w / 2, BASE - h - 14, 27, "#fff", "m", "middle")
        month = int(key[5:])
        if month in (1, 7) or i == 0 and month not in (6, 12):
            late = x > 1040  # keep the last label inside the panel
            body += text(f"{MONTHS[month - 1]} {key[:4]}", x + w if late else x, BASE + 38, 23, DIM, anchor="end" if late else "start")
    body += f'<path d="M{X} {BASE + .5}h{W}" stroke="{LINE}" stroke-width="2"/>'

    body += text("Languages", 64, 590, 52, font="x", track=-20)
    body += text("By code size across my public repositories", 66, 632, 27, DIM)
    total = sum(n for _, n in gh["langs"])
    top5 = gh["langs"][:5]
    rows = [(k.replace("Jupyter Notebook", "Jupyter"), n, c) for (k, n), c in zip(top5, LANGS)]
    rest = total - sum(n for _, n in top5)
    if rest:
        rows.append(("Other", rest, "#6B6F82"))
    x, usable = 64, 1072 - 3 * (len(rows) - 1)
    bar = ""
    for k, n, c in rows:
        w = usable * n / total
        bar += f'<rect x="{x:.1f}" y="668" width="{w:.1f}" height="22" fill="{c}"/>'
        x += w + 3
    body += f'<g clip-path="url(#c)">{bar}</g>'
    for i, (k, n, c) in enumerate(rows):
        x, y = 64 + (i % 3) * 372, 744 + (i // 3) * 50
        body += f'<circle cx="{x + 9}" cy="{y - 9}" r="9" fill="{c}"/>'
        body += text(k, x + 32, y, 27, SOFT, "m") + text(f"{100 * n / total:.1f}%", x + 32 + width(k, 27, "m") + 14, y, 27, DIM)
    body += f'<path d="M64 846h1072" stroke="{LINE}" stroke-width="2"/>'
    for i, (v, label) in enumerate(((gh["repos"], "public repositories"), (gh["prs"], "public pull requests"), (gh["contributed"], "public repos contributed to"))):
        body += text(f"{v:,}", 64 + i * 372, 930, 62, GOLD, "x", track=-20) + text(label, 66 + i * 372, 970, 27, DIM)
    return svg("04b-activity", "GitHub activity by month, languages and totals", "", f'''<defs>
<linearGradient id="m" gradientUnits="userSpaceOnUse" x1="0" y1="{BASE - TALL}" x2="0" y2="{BASE}"><stop stop-color="#FFC46B"/><stop offset="1" stop-color="#E0447A"/></linearGradient>
<clipPath id="c"><rect x="64" y="668" width="1072" height="22" rx="6"/></clipPath></defs>{body}''')


def judges(cf, lc):
    blue, amber = "#4CC3FF", "#FF9A3D"
    body = text(f"{cf['rating']:,}", 39, 92, 76, "#fff", "x", track=-22)
    body += text(f"rating, {cf['rank']}", 41, 134, 27, DIM)
    h = cf["history"]
    if len(h) > 1:
        lo, hi = min(h), max(h)
        pts = [(44 + 470 * i / (len(h) - 1), 300 - 110 * (v - lo) / ((hi - lo) or 1)) for i, v in enumerate(h)]
        d = "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        body += (f'<path d="M{d}L514 320H44Z" fill="url(#a)"/><path d="M{d}" fill="none" stroke="{blue}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="7" fill="{blue}" stroke="{BG}" stroke-width="3"/>')
    body += text(f"{len(h)} rated contests. Peak {cf['peak']:,}.", 41, 366, 25, DIM)

    s = lc["solved"]
    body += text(f"{s['All']:,}", 639, 92, 76, "#fff", "x", track=-22) + text("problems solved", 641, 134, 27, DIM)
    top = max(s["Easy"], s["Medium"], s["Hard"], 1)
    for i, k in enumerate(("Easy", "Medium", "Hard")):
        y, w = 202 + i * 50, max(8, 290 * s[k] / top)
        body += text(k, 641, y, 26, SOFT, "m")
        body += f'<rect x="765" y="{y - 16}" width="{w:.1f}" height="14" rx="4" fill="{amber}"/>' + text(str(s[k]), 765 + w + 14, y, 26, "#fff", "m")
    body += text(f"Contest rating {lc['rating']:,}.", 641, 366, 25, DIM)
    return svg("05c-judges", "Codeforces and LeetCode results", "", f'''<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{blue}" stop-opacity=".35"/><stop offset="1" stop-color="{blue}" stop-opacity="0"/></linearGradient></defs>{body}''')


def quote():
    words, who = QUOTES[dt.datetime.now(dt.timezone.utc).date().toordinal() % len(QUOTES)]
    size = 56 if len(words) < 60 else 46
    lines = [""]
    for w in words.split():
        trial = f"{lines[-1]} {w}".strip()
        if width(trial, size, "x", -18) > 980:
            lines.append(w)
        else:
            lines[-1] = trial
    lead = size * 1.28
    y = 215 - lead * (len(lines) - 1) / 2
    body = "".join(text(l, 600, y + i * lead, size, "#fff", "x", "middle", -18) for i, l in enumerate(lines))
    body += text(who, 600, y + lead * (len(lines) - 1) + 62, 30, GOLD, anchor="middle")
    rnd = random.Random(11)
    stars = "".join(f'<circle cx="{rnd.uniform(20, 1180):.0f}" cy="{rnd.uniform(15, 400):.0f}" r="{rnd.uniform(.7, 1.9):.1f}" '
                    f'style="animation-delay:{-rnd.uniform(0, 6):.1f}s"/>' for _ in range(80))
    limb = '<circle cx="600" cy="1960" r="1500"'
    css = (".s circle{animation:t 6s ease-in-out infinite}@keyframes t{0%,100%{opacity:.65}50%{opacity:.15}}"
           ".g{animation:g 8s ease-in-out infinite}@keyframes g{50%{opacity:.65}}")
    return svg("09-quote", "Quote of the day", css, f'''<defs><filter id="b" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="30"/></filter><filter id="n"><feGaussianBlur stdDeviation="5"/></filter>
<linearGradient id="l" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0"><stop stop-color="#7A3BFF" stop-opacity="0"/><stop offset=".25" stop-color="#C0307A"/><stop offset=".5" stop-color="#FFD9A0"/><stop offset=".75" stop-color="#C0307A"/><stop offset="1" stop-color="#7A3BFF" stop-opacity="0"/></linearGradient></defs>
<g><g class="s" fill="#E6E3EE">{stars}</g>
<g class="g">{limb} fill="none" stroke="url(#l)" stroke-width="60" filter="url(#b)"/></g>{limb} fill="none" stroke="url(#l)" stroke-width="12" filter="url(#n)"/>{limb} fill="#050609" stroke="url(#l)" stroke-width="3"/></g>{body}''')


def signal(d):
    items = [("Last push", d["latest"]), ("Contributions", f"{sum(n for _, n in d['github']['days']):,}"),
             ("Codeforces", f"{d['codeforces']['rating']:,}"), ("LeetCode", f"{d['leetcode']['solved']['All']:,} solved"),
             ("Public repositories", str(d["github"]["repos"])), ("Visitor stars", str(len(d["stars"])))]
    x, strip = 0, ""
    for label, value in items:
        strip += f'<path d="M{x + 8} 50l7-9 7 9-7 9z" fill="#FF5C8A"/>' + text(label, x + 42, 60, 28, DIM)
        x += 42 + width(label, 28) + 14
        strip += text(value, x, 60, 28, "#fff", "m")
        x += width(value, 28, "m") + 46
    copies = math.ceil(1200 / x) + 1
    css = f".t{{animation:t {x / 55:.0f}s linear infinite}}@keyframes t{{to{{transform:translateX({-x:.1f}px)}}}}"
    return svg("01b-signal", "Live numbers", css, '<defs><linearGradient id="e"><stop stop-color="#000"/><stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="k"><rect width="1200" height="100" fill="url(#e)"/></mask></defs><g mask="url(#k)"><g class="t">'
               + "".join(f'<g transform="translate({i * x:.1f})">{strip}</g>' for i in range(copies)) + "</g></g>")


STARS = {"gold": "#FFC46B", "pink": "#FF5C8A", "violet": "#A985FF", "blue": "#5CC8FF"}


def spark(x, y, r, c):
    k = r * .12
    return f'<path d="M{x} {y - r}Q{x + k} {y - k} {x + r} {y}Q{x + k} {y + k} {x} {y + r}Q{x - k} {y + k} {x - r} {y}Q{x - k} {y - k} {x} {y - r}Z" fill="{c}"/>'


def sky(people):
    CX, CY, shown = 600, 545, people[-100:]

    def spot(i):
        a, far = i * 2.39996 - .5, 178 + 27 * math.sqrt(i * 1.15)
        return round(CX + far * 1.08 * math.cos(a) * 1.05, 1), round(CY + far * .62 * math.sin(a) * 1.05, 1)

    body = text("Leave a star", 600, 118, 84, font="x", anchor="middle", track=-22)
    body += text("Pick a colour below. Your name joins my sky in a few minutes.", 600, 176, 31, DIM, anchor="middle")
    for i, (rx, turn) in enumerate(((215, 90), (350, 140), (500, 200))):
        body += (f'<g transform="translate({CX} {CY}) scale(1 .58)"><circle r="{rx}" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="1.5"/>'
                 f'<g class="o" style="animation-duration:{turn / 4:.0f}s"><circle cx="{rx}" r="5" fill="#FFF3E0"/></g></g>')
    path = "L".join(f"{x} {y}" for x, y in map(spot, range(len(shown))))
    if 1 < len(shown) <= 24:
        body += f'<path d="M{path}" fill="none" stroke="#fff" stroke-opacity=".10"/>'
    for i, (who, c) in enumerate(shown):
        x, y = spot(i)
        body += f'<g class="v" style="animation-delay:{-(i * 1.3) % 5:.1f}s"><circle cx="{x}" cy="{y}" r="20" fill="{STARS[c]}" opacity=".16"/>{spark(x, y, 17, STARS[c])}</g>'
    # Names go beside their stars wherever there is room, newest visitors first.
    x, y = spot(len(shown))
    taken = [(CX - 66, CY - 66, CX + 66, CY + 66), (x - 38, y - 38, x + 38, y + 38)]
    taken += [(a - 15, b - 15, a + 15, b + 15) for a, b in map(spot, range(len(shown)))]
    for i in reversed(range(len(shown))):
        (x, y), who = spot(i), shown[i][0]
        w = width(who, 21)
        for left, base in ((x - w / 2, y + 38), (x - w / 2, y - 24), (x + 24, y + 7), (x - 24 - w, y + 7)):
            box = (left - 4, base - 18, left + w + 4, base + 6)
            if box[0] > 8 and box[2] < 1192 and not any(box[0] < t[2] and box[2] > t[0] and box[1] < t[3] and box[3] > t[1] for t in taken):
                taken.append(box)
                body += text(who, left, base, 21, SOFT)
                break
    x, y = spot(len(shown))
    body += f'<g class="v"><circle cx="{x}" cy="{y}" r="36" fill="none" stroke="#FFC46B" stroke-width="2" stroke-dasharray="5 6"/></g>' + text("you?", x, y + 8, 24, GOLD, "m", "middle")
    body += f'<circle cx="{CX}" cy="{CY}" r="185" fill="url(#sun)"/><circle cx="{CX}" cy="{CY}" r="60" fill="#050609" stroke="#FFF3E0" stroke-width="3"/>'
    body += text("me", CX, CY + 11, 38, "#fff", "m", "middle")
    n = len(people)
    body += text("Be the first star in this sky." if not n else f"{n:,} {'visitor has' if n == 1 else 'visitors have'} lit a star.", 600, 918, 31, GOLD, anchor="middle")
    return svg("10-sky", "A galaxy of visitors' stars",
               f".o{{animation:o 30s linear infinite}}@keyframes o{{to{{transform:rotate(360deg)}}}}.v{{animation:v 5s ease-in-out infinite}}@keyframes v{{50%{{opacity:.55}}}}",
               '<defs><radialGradient id="sun"><stop offset=".3" stop-color="#FFD9A0" stop-opacity=".9"/><stop offset=".5" stop-color="#FF5C8A" stop-opacity=".35"/><stop offset="1" stop-color="#7A3BFF" stop-opacity="0"/></radialGradient></defs>' + body)


if __name__ == "__main__":
    data = gather()
    for name, art in (("04-eclipse", eclipse(data["github"])), ("04b-activity", activity(data["github"])),
                      ("05c-judges", judges(data["codeforces"], data["leetcode"])), ("09-quote", quote()), ("01b-signal", signal(data)), ("10-sky", sky(data["stars"]))):
        (ASSETS / f"{name}.svg").write_text(art, encoding="utf-8")
        print(f"Wrote {name}.svg")
