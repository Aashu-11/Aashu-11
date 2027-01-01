"""Draws assets/04-eclipse.svg from the last year of GitHub contributions.

One ray per day, clockwise from the top. Ray length is that day's count.
Standard library only. Needs GITHUB_TOKEN and GH_USER; without a token
it draws the eclipse with no corona.
"""
import colorsys
import json
import math
import os
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "04-eclipse.svg"
GLYPHS = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
BG, DIM = "#090A10", "#B9BDCC"
CX, CY, R = 366, 390, 150
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def text(s, x, y, size, fill="#fff", font="r", anchor="start", track=0):
    """Text drawn as outlines, so it looks the same on every device."""
    k = size / 1000
    width = sum(GLYPHS[font][c][0] + track for c in s) * k
    x -= width / 2 if anchor == "middle" else 0
    out = f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})" fill="{fill}">'
    pen = 0
    for c in s:
        advance, path = GLYPHS[font][c]
        if path:
            out += f'<path transform="translate({pen})" d="{path}"/>'
        pen += advance + track
    return out + "</g>"


def fetch(user, token):
    query = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors") or not (body.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub API error: {body.get('errors') or 'user not found'}")
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


def streaks(counts):
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    # Today may simply not have a commit yet, so it does not break the streak.
    tail = counts[:-1] if counts and counts[-1] == 0 else counts
    current = 0
    for n in reversed(tail):
        if not n:
            break
        current += 1
    return current, best


def colour(t):
    """Gold through red and magenta to violet, then back to gold."""
    u = 1 - abs(2 * t - 1)
    r, g, b = colorsys.hls_to_rgb((0.115 - 0.40 * u) % 1, 0.66, 1)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def point(angle, radius):
    return f"{CX + radius * math.sin(angle):.1f} {CY - radius * math.cos(angle):.1f}"


def corona(days):
    peak = max([n for _, n in days] + [1])
    glow = rays = labels = ""
    for i, (date, n) in enumerate(days):
        t = i / len(days)
        a = t * 2 * math.pi
        if n:
            length = 14 + 156 * (n / peak) ** 0.6
            c = colour(t)
            glow += f'<path d="M{point(a, R)}L{point(a, R + length)}" stroke="{c}"/>'
            rays += (f'<path d="M{point(a - .0075, R)}L{point(a, R + length)}L{point(a + .0075, R)}Z" fill="{c}"/>')
        else:
            rays += f'<path d="M{point(a, R + 5)}L{point(a, R + 9)}" stroke="#4A4D60" stroke-width="2"/>'
        if date[8:] == "01" and i < len(days) - 10:  # the year wraps, so skip a repeat
            x, y = point(a, R + 184).split()
            labels += text(MONTHS[int(date[5:7]) - 1], float(x), float(y) + 7, 22, DIM, anchor="middle")
    return glow, rays, labels


def render(total, days):
    lit = days is not None
    glow, rays, labels = corona(days or [("", 0)] * 365)
    body = text("One year", 745, 190, 76, font="x", track=-22)
    body += text("Each ray is one day.", 748, 242, 28, DIM)
    body += text("The longer, the busier.", 748, 278, 28, DIM)
    if lit:
        now, best = streaks([n for _, n in days])
        for y, value, label in ((400, f"{total:,}", "contributions"), (510, str(now), "days, current streak"),
                                (620, str(best), "days, longest streak")):
            body += text(value, 745, y, 64, "#FFC46B", "x", track=-20) + text(label, 748, y + 36, 27, DIM)
    else:
        body += text("The corona appears after", 748, 400, 28, "#FFC46B")
        body += text("the first workflow run.", 748, 436, 28, "#FFC46B")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 780" role="img"><title>A year of GitHub contributions as a solar eclipse</title>
<style>.g{{transform-origin:{CX}px {CY}px;animation:p 7s ease-in-out infinite}}@keyframes p{{50%{{transform:scale(1.05);opacity:.6}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><filter id="b" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="16"/></filter><filter id="s" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>
<radialGradient id="h" gradientUnits="userSpaceOnUse" cx="{CX}" cy="{CY}" r="330"><stop offset=".42" stop-color="#FFB98A" stop-opacity=".5"/><stop offset=".6" stop-color="#C0307A" stop-opacity=".16"/><stop offset="1" stop-color="#C0307A" stop-opacity="0"/></radialGradient></defs>
<rect width="1200" height="780" rx="14" fill="{BG}"/><circle cx="{CX}" cy="{CY}" r="330" fill="url(#h)" opacity="{1 if lit else .45}"/>
<g class="g" filter="url(#b)" stroke-width="9" opacity=".85">{glow}</g>{rays}
<circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="#FFE6C4" stroke-width="10" filter="url(#s)"/><circle cx="{CX}" cy="{CY}" r="{R}" fill="#050609" stroke="#FFF3E0" stroke-width="2"/>{labels}{body}</svg>'''


if __name__ == "__main__":
    token = os.environ.get("GITHUB_TOKEN")
    total, days = fetch(os.environ.get("GH_USER", "Aashu-11"), token) if token else (0, None)
    OUT.write_text(render(total, days), encoding="utf-8")
    print(f"Wrote {OUT.name}: {total} contributions")
