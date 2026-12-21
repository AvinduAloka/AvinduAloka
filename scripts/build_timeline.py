"""Builds assets/timeline-light.svg and -dark.svg: a year-by-year timeline of your real GitHub activity.

Usage:
    python scripts/build_timeline.py            # reads GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER
    python scripts/build_timeline.py <login>

The latest year is the highlighted card; earlier years are faded. With no token the cards show "-",
so no numbers are ever invented.
"""
import base64
import collections
import datetime as dt
import io
import json
import os
import sys
import urllib.request

from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
YEARS = 3

# dark mode = white highlight card, light mode = dark highlight card (no green anywhere)
THEMES = {
    "dark": dict(hl="#f0f6fc", hl_title="#0d1117", panel="#0d1117", panel_text="#e6edf3", panel_line="#30363d",
                 year="#f0f6fc", year_dim="#6e7681", dots="#484f58",
                 dim_fill="#161b22", dim_title="#6e7681", dim_text="#7d8590", dim_line="#262c34", node_bg="#0d1117"),
    "light": dict(hl="#1f2328", hl_title="#ffffff", panel="#ffffff", panel_text="#1f2328", panel_line="#d0d7de",
                  year="#1f2328", year_dim="#8c959f", dots="#afb8c1",
                  dim_fill="#f6f8fa", dim_title="#8c959f", dim_text="#6e7781", dim_line="#e1e4e8", node_bg="#ffffff"),
}

W, CARD_W, GAP, PAD = 888, 276, 18, 3
HEAD_H, ROW_H, TOP = 74, 64, 92
RADIUS = 22


# ------------------------------------------------------------------ data
def gql(query, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-timeline"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]


def fetch(login, token):
    now = dt.datetime.now(dt.timezone.utc)
    created = gql('{user(login:"%s"){createdAt}}' % login, token)["createdAt"]
    first_year = max(int(created[:4]), now.year - YEARS + 1)
    years = list(range(first_year, now.year + 1))
    frags = []
    for y in years:
        to = min(now, dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
        frags.append(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{to}"){{'
                     'totalCommitContributions totalIssueContributions totalPullRequestContributions '
                     'contributionCalendar{totalContributions}}')
    q = ('{user(login:"%s"){createdAt %s repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,'
         'orderBy:{field:CREATED_AT,direction:DESC}){nodes{name createdAt primaryLanguage{name}}}}}'
         % (login, " ".join(frags)))
    u = gql(q, token)
    repos = collections.defaultdict(list)
    for n in u["repositories"]["nodes"]:
        repos[int(n["createdAt"][:4])].append((n["name"], (n["primaryLanguage"] or {}).get("name")))
    out = []
    for y in years:
        c = u[f"y{y}"]
        langs = [l for _, l in repos[y] if l]
        out.append(dict(year=y, total=c["contributionCalendar"]["totalContributions"],
                        commits=c["totalCommitContributions"], prs=c["totalPullRequestContributions"],
                        issues=c["totalIssueContributions"], repos=len(repos[y]), names=[nm for nm, _ in repos[y]],
                        lang=collections.Counter(langs).most_common(1)[0][0] if langs else None,
                        first=(y == int(created[:4]))))
    return out


def empty():
    y = dt.date.today().year
    return [dict(year=y - 2 + i, total=None, first=False) for i in range(YEARS)]


# ------------------------------------------------------------------ drawing
def load(w):
    with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
        raw = f.read()
    t = TTFont(io.BytesIO(base64.b64decode(raw)))
    return raw, t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm


RAW4, CMAP, HMTX, UPM = load("400")
RAW7, _, _, _ = load("700")


def width(text, size):
    return sum(HMTX[CMAP.get(ord(ch), CMAP[32])][0] for ch in text) / UPM * size * 1.03


def wrap(text, size, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if width(trial, size) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


def rows_for(d):
    if d["total"] is None:
        return ["Waiting for the first automatic update.", "-", "-"]
    def short(nm):
        return nm if len(nm) <= 20 else nm[:18] + ".."
    names = [short(nm) for nm in d.get("names", [])]
    lang = f" Mostly {d['lang']}." if d["lang"] else ""
    if not d["repos"]:
        r3 = "No new public repositories this year."
    else:
        more = lambda k: (f" and {len(names) - k} more" if len(names) > k else "")
        options = [f"New: {', '.join(names[:2])}{more(2)}.{lang}",
                   f"New: {', '.join(names[:2])}{more(2)}.",
                   f"New: {names[0]}{more(1)}.",
                   f"{d['repos']} new repositories."]
        r3 = next((o for o in options if len(wrap(o, 12.5, CARD_W - 56)) <= 3), options[-1])
    return [f"{d['total']:,} contributions on GitHub in {d['year']}.",
            f"{d['commits']:,} commits, {d['prs']:,} pull requests and {d['issues']:,} issues opened.", r3]


def title_for(d, i, n):
    if d.get("first"):
        return "The Beginning"
    return "Latest Year" if i == n - 1 else "Growing"


def build(data, theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    n = len(data)
    height = TOP + HEAD_H + ROW_H * 3 + 30 + 16
    total_w = n * CARD_W + (n - 1) * GAP
    x0 = (W - total_w) / 2
    css = (f"@font-face{{font-family:'Google Sans';font-weight:400;src:url(data:font/ttf;base64,{RAW4}) format('truetype')}}"
           f"@font-face{{font-family:'Google Sans';font-weight:700;src:url(data:font/ttf;base64,{RAW7}) format('truetype')}}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}">',
           f'<defs><style>{css}</style></defs>']
    centers = [x0 + i * (CARD_W + GAP) + CARD_W / 2 for i in range(n)]
    for i, d in enumerate(data):
        feat = i == n - 1
        cx = centers[i]
        x = cx - CARD_W / 2
        # year label + dotted connector to the next year
        out.append(f'<text x="{cx:.0f}" y="38" {FF} font-size="19" font-weight="700" text-anchor="middle" '
                   f'fill="{c["year"] if feat else c["year_dim"]}">{d["year"]}</text>')
        if i < n - 1:
            lx1, lx2 = cx + 34, centers[i + 1] - 34
            out.append(f'<line x1="{lx1:.0f}" y1="33" x2="{lx2:.0f}" y2="33" stroke="{c["dots"]}" '
                       f'stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round"/>')
        # card
        h = HEAD_H + ROW_H * 3 + 30
        if feat:
            out.append(f'<rect x="{x:.0f}" y="{TOP}" width="{CARD_W}" height="{h}" rx="{RADIUS}" fill="{c["hl"]}"/>')
            out.append(f'<rect x="{x + 5:.0f}" y="{TOP + HEAD_H}" width="{CARD_W - 10}" height="{h - HEAD_H - 5}" '
                       f'rx="{RADIUS - 6}" fill="{c["panel"]}"/>')
        else:
            out.append(f'<rect x="{x:.0f}" y="{TOP}" width="{CARD_W}" height="{h}" rx="{RADIUS}" fill="{c["dim_fill"]}"/>')
        # node
        out.append(f'<circle cx="{cx:.0f}" cy="{TOP}" r="13" fill="{c["node_bg"]}" stroke="{c["hl"] if feat else c["dots"]}" stroke-width="3"/>')
        out.append(f'<circle cx="{cx:.0f}" cy="{TOP}" r="5" fill="{c["hl"] if feat else c["dots"]}"/>')
        out.append(f'<text x="{cx:.0f}" y="{TOP + 44}" {FF} font-size="19" font-weight="700" text-anchor="middle" '
                   f'fill="{c["hl_title"] if feat else c["dim_title"]}">{title_for(d, i, n)}</text>')
        # rows
        txt = c["panel_text"] if feat else c["dim_text"]
        line = c["panel_line"] if feat else c["dim_line"]
        for r, text in enumerate(rows_for(d)):
            top = TOP + HEAD_H + 12 + r * ROW_H
            lines = wrap(text, 12.5, CARD_W - 56)[:3]
            if r:
                out.append(f'<line x1="{x + 24:.0f}" y1="{top - 4}" x2="{x + CARD_W - 24:.0f}" y2="{top - 4}" '
                           f'stroke="{line}" stroke-width="1" stroke-dasharray="2 3"/>')
            y0 = top + (ROW_H - 12 - len(lines) * 17) / 2 + 13
            for k, ln in enumerate(lines):
                out.append(f'<text x="{cx:.0f}" y="{y0 + k * 17:.0f}" {FF} font-size="12.5" font-weight="400" '
                           f'text-anchor="middle" fill="{txt}">{esc(ln)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER")
    token = os.environ.get("GITHUB_TOKEN")
    live = bool(login and token)
    data = fetch(login, token) if live else empty()
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(ASSETS, f"timeline-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(build(data, theme))
    print("wrote timeline", "(live data)" if live else "(empty state)")


if __name__ == "__main__":
    main()
