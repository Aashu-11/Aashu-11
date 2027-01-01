"""Draws every live panel of the README, from real data, as plain SVG files.

  04-eclipse.svg   every day since the first contribution, as a solar corona
  04b-activity.svg months, languages and totals from GitHub
  05c-judges.svg   Codeforces and LeetCode
  09-quote.svg     a new quote each day

Standard library only. Needs GITHUB_TOKEN. If a source is down, its last good
answer (scripts/last_good.json) is drawn instead, so a panel never goes blank.
"""
import colorsys
import datetime as dt
import json
import math
import os
import random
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


def svg(w, h, title, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img"><title>{title}</title>'
            f'<style>{css}{CALM}</style>{body}</svg>')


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


def gather():
    data = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    for name, source in (("github", github), ("codeforces", codeforces), ("leetcode", leetcode)):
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
    return svg(W, H, "Every day of GitHub contributions as a solar corona", css, f'''
<defs><filter id="b" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="17"/></filter>
<filter id="s" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="6"/></filter>
<radialGradient id="h" gradientUnits="userSpaceOnUse" cx="{CX}" cy="{CY}" r="430"><stop offset=".42" stop-color="#FFC08A" stop-opacity=".75"/><stop offset=".62" stop-color="#E0447A" stop-opacity=".38"/><stop offset="1" stop-color="#7A3BFF" stop-opacity=".08"/></radialGradient></defs>
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>{halo}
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
    return svg(1200, 1020, "GitHub activity by month, languages and totals", "", f'''<defs>
<linearGradient id="m" gradientUnits="userSpaceOnUse" x1="0" y1="{BASE - TALL}" x2="0" y2="{BASE}"><stop stop-color="#FFC46B"/><stop offset="1" stop-color="#E0447A"/></linearGradient>
<clipPath id="c"><rect x="64" y="668" width="1072" height="22" rx="6"/></clipPath></defs>
<rect width="1200" height="1020" rx="14" fill="{BG}"/>{body}''')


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
    return svg(1200, 410, "Codeforces and LeetCode results", "", f'''<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{blue}" stop-opacity=".35"/><stop offset="1" stop-color="{blue}" stop-opacity="0"/></linearGradient></defs>
<rect width="1200" height="410" fill="{BG}"/>{body}''')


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
    return svg(1200, 580, "Quote of the day", css, f'''<defs><clipPath id="c"><rect width="1200" height="580" rx="14"/></clipPath>
<filter id="b" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="30"/></filter><filter id="n"><feGaussianBlur stdDeviation="5"/></filter>
<linearGradient id="l" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0"><stop stop-color="#7A3BFF" stop-opacity="0"/><stop offset=".25" stop-color="#C0307A"/><stop offset=".5" stop-color="#FFD9A0"/><stop offset=".75" stop-color="#C0307A"/><stop offset="1" stop-color="#7A3BFF" stop-opacity="0"/></linearGradient></defs>
<g clip-path="url(#c)"><rect width="1200" height="580" fill="{BG}"/><g class="s" fill="#E6E3EE">{stars}</g>
<g class="g">{limb} fill="none" stroke="url(#l)" stroke-width="60" filter="url(#b)"/></g>{limb} fill="none" stroke="url(#l)" stroke-width="12" filter="url(#n)"/>{limb} fill="#050609" stroke="url(#l)" stroke-width="3"/></g>{body}''')


if __name__ == "__main__":
    data = gather()
    for name, art in (("04-eclipse", eclipse(data["github"])), ("04b-activity", activity(data["github"])),
                      ("05c-judges", judges(data["codeforces"], data["leetcode"])), ("09-quote", quote())):
        (ASSETS / f"{name}.svg").write_text(art, encoding="utf-8")
        print(f"Wrote {name}.svg")
