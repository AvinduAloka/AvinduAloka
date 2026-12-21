"""Builds assets/activity-light.svg and assets/activity-dark.svg from your real weekly GitHub contributions.

Usage:
    python scripts/build_activity_card.py            # reads GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER
    python scripts/build_activity_card.py <login>    # override the GitHub username

With no token the cards are drawn in an empty state, so no numbers are ever invented.
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
WEEKS = 12
RADIUS = 4

THEMES = {
    "light": dict(card="#ffffff", border="#d0d7de", text="#1f2328", sub="#59636e", axis="#3d444d",
                  grid="#eaeef2", bar="#d8dee4", accent="#c2410c", box="#ffffff", pill_bg="#dafbe1",
                  pill_tx="#1a7f37", tip_bg="#1f2328", tip_tx="#ffffff", stat="#f6f8fa"),
    "dark": dict(card="#0d1117", border="#30363d", text="#f0f6fc", sub="#9198a1", axis="#c9d1d9",
                 grid="#21262d", bar="#2f353d", accent="#f0883e", box="#161b22", pill_bg="#12261e",
                 pill_tx="#3fb950", tip_bg="#f0f6fc", tip_tx="#0d1117", stat="#161b22"),
}

# Skill levels shown in the right-hand chart. These are my own ratings, not GitHub data: edit freely.
# One colour (red), darker for higher levels.
SKILLS = [
    ("C#", 80, "#b91c1c"),
    ("PHP", 60, "#dc2626"),
    ("React", 60, "#ef4444"),
    ("JavaScript", 40, "#f87171"),
    ("Python", 30, "#fca5a5"),
]

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{ firstDay contributionDays{ contributionCount } }
      }
    }
  }
}"""


LANG_QUERY = """
query($login:String!){
  user(login:$login){
    repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){
      nodes{ languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } }
    }
  }
}"""


def gql(query, login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-activity-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]


def fetch(login, token):
    cal = gql(QUERY, login, token)["contributionsCollection"]["contributionCalendar"]
    all_weeks = [(w["firstDay"], sum(d["contributionCount"] for d in w["contributionDays"]))
                 for w in cal["weeks"]]
    sizes, colors = {}, {}
    for repo in gql(LANG_QUERY, login, token)["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            sizes[n] = sizes.get(n, 0) + e["size"]
            colors[n] = e["node"]["color"] or "#8b949e"
    total_size = sum(sizes.values()) or 1
    langs = [(n, v / total_size * 100, colors[n]) for n, v in sorted(sizes.items(), key=lambda kv: -kv[1])[:5]]
    return cal["totalContributions"], all_weeks, langs


def empty_weeks():
    today = dt.date.today()
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7)  # Sunday
    return [((start - dt.timedelta(weeks=WEEKS - 1 - i)).isoformat(), 0) for i in range(WEEKS)]


def nice_step(raw):
    raw = max(raw, 1)
    p = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * p:
            return m * p
    return 10 * p


def font_css():
    css = ""
    for w in ("500", "700"):
        with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
            css += (f"@font-face{{font-family:'Google Sans';font-weight:{w};"
                    f"src:url(data:font/ttf;base64,{f.read()}) format('truetype')}}")
    return css


def text_width(s, size, factor=0.56):
    return sum(size * (0.3 if ch in ",." else factor) for ch in s)


def build(total, all_weeks, langs, live, theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    weeks = all_weeks[-WEEKS:]
    vals = [v for _, v in weeks]
    last, last12 = vals[-1], sum(vals)
    mx = max(vals + [1])
    step = nice_step(mx / 4)
    top = step * 4 if mx <= step * 4 else step * math.ceil(mx / step)
    ticks = int(top / step)

    K = 0.75                      # whole card is drawn at 75% so its text is small
    W, H = 1184, 312
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(W * K)}" height="{round(H * K)}" viewBox="0 0 {round(W * K)} {round(H * K)}">',
         f'<defs><style>{font_css()}</style></defs>', f'<g transform="scale({K})">']

    def header(x, glyph, title, sub):
        s.append(f'<g fill="none" stroke="{c["text"]}" stroke-width="1.8" stroke-linecap="round" '
                 f'stroke-linejoin="round" transform="translate({x},2)">{glyph}</g>')
        s.append(f'<text x="{x + 34}" y="16" {FF} font-size="15" font-weight="700" fill="{c["text"]}">{title}</text>')
        s.append(f'<text x="{x + 34}" y="35" {FF} font-size="12" font-weight="500" fill="{c["sub"]}">{sub}</text>')

    # ---------- column 1: contributions ----------
    header(0, '<path d="M6 24v-6M14 24v-14M22 24v-9"/>', "Contributions", "Public activity, updated daily")
    big = f"{total:,}"
    s.append(f'<text x="0" y="96" {FF} font-size="52" font-weight="700" fill="{c["text"]}" letter-spacing="-2">{big}</text>')
    px = text_width(big, 52) + 14
    pill = f"+{last} this week"
    pw = text_width(pill, 12, 0.6) + 34
    s.append(f'<rect x="{px:.0f}" y="64" width="{pw:.0f}" height="26" rx="{RADIUS}" fill="{c["pill_bg"]}"/>')
    s.append(f'<text x="{px + 12:.0f}" y="82" {FF} font-size="12" font-weight="700" fill="{c["pill_tx"]}">↑  {pill}</text>')
    desc = (f"{last12:,} in the last twelve weeks" if live else "Waiting for the first automatic update.")
    s.append(f'<text x="0" y="122" {FF} font-size="12" font-weight="500" fill="{c["sub"]}">{desc}</text>')

    cx0, cx1, cy0, cy1 = 32, 560, 150, 256
    slot, bw = (cx1 - cx0) / WEEKS, 12
    for i in range(ticks + 1):
        y = cy1 - (cy1 - cy0) * i / ticks
        s.append(f'<line x1="{cx0}" y1="{y:.1f}" x2="{cx1}" y2="{y:.1f}" stroke="{c["grid"]}"/>')
        s.append(f'<text x="{cx0 - 8}" y="{y + 4:.1f}" {FF} font-size="11" font-weight="500" fill="{c["axis"]}" '
                 f'text-anchor="end">{int(step * i)}</text>')
    prev_month = None
    for i, (first, v) in enumerate(weeks):
        d = dt.date.fromisoformat(first)
        x = cx0 + slot * i + (slot - bw) / 2
        h = (cy1 - cy0) * v / top
        if v:
            s.append(f'<rect x="{x:.1f}" y="{cy1 - h:.1f}" width="{bw}" height="{h:.1f}" rx="2" '
                     f'fill="{c["accent"] if i == len(weeks) - 1 else c["bar"]}"/>')
        label = d.strftime("%b ") + str(d.day) if (i == 0 or d.month != prev_month) else str(d.day)
        prev_month = d.month
        s.append(f'<text x="{x + bw / 2:.1f}" y="{cy1 + 18}" {FF} font-size="10" font-weight="500" fill="{c["axis"]}" '
                 f'text-anchor="middle">{label}</text>')

    # ---------- column 2: top languages ----------
    x0, tw = 624, 560
    header(x0, '<path d="M11 8l-6 8 6 8M21 8l6 8-6 8"/>', "Skill Level", "My own rating of how comfortable I am")
    rows = SKILLS
    for i, (name, pct, color) in enumerate(rows[:5]):
        y = 84 + i * 42
        s.append(f'<text x="{x0}" y="{y}" {FF} font-size="13" font-weight="700" fill="{c["text"]}">{name}</text>')
        s.append(f'<text x="{x0 + tw}" y="{y}" {FF} font-size="13" font-weight="500" fill="{c["sub"]}" '
                 f'text-anchor="end">{pct:.0f}%</text>' if pct else
                 f'<text x="{x0 + tw}" y="{y}" {FF} font-size="13" font-weight="500" fill="{c["sub"]}" text-anchor="end">-</text>')
        s.append(f'<rect x="{x0}" y="{y + 9}" width="{tw}" height="8" rx="4" fill="{c["grid"]}"/>')
        if pct:
            s.append(f'<rect x="{x0}" y="{y + 9}" width="{max(tw * pct / 100, 8):.1f}" height="8" rx="4" fill="{color}"/>')
    s.append("</g></svg>")
    return "\n".join(s)


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER")
    token = os.environ.get("GITHUB_TOKEN")
    if login and token:
        total, weeks, langs = fetch(login, token)
        live = True
    else:
        total, weeks, langs, live = 0, empty_weeks(), [], False
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        path = os.path.join(ASSETS, f"activity-{theme}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(build(total, weeks, langs, live, theme))
        print("wrote", path, "(live data)" if live else "(empty state)")


if __name__ == "__main__":
    main()
