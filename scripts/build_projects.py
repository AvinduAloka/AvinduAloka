"""Builds project cards from your real GitHub repositories and fills the README block between
<!-- PROJECTS:START --> and <!-- PROJECTS:END -->.

Cards: assets/project-<n>-light.svg and -dark.svg (n = 1..6). Pinned repositories come first, then your
most recently pushed public repositories (forks and the profile repo itself are skipped).

Usage:
    python scripts/build_projects.py            # reads GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER
    python scripts/build_projects.py <login>

With no token nothing is invented: the README block just says the projects appear after the first update.
"""
import base64
import io
import json
import os
import re
import sys
import urllib.request

from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
README = os.path.join(ROOT, "README.md")
MAX = 6
W, H, RADIUS = 280, 150, 4
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"

THEMES = {
    "dark": dict(border="#30363d", hover="#ffffff", title="#f0f6fc", body="#9198a1", meta="#9198a1"),
    "light": dict(border="#d0d7de", hover="#1f2328", title="#1f2328", body="#59636e", meta="#59636e"),
}

QUERY = """
query($login:String!){
  user(login:$login){
    pinnedItems(first:6, types:REPOSITORY){
      nodes{ ... on Repository{ name url description stargazerCount forkCount primaryLanguage{ name color } } }
    }
    repositories(first:12, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false,
                 orderBy:{field:PUSHED_AT, direction:DESC}){
      nodes{ name url description stargazerCount forkCount primaryLanguage{ name color } }
    }
  }
}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-projects"})
    with urllib.request.urlopen(req, timeout=30) as r:
        u = json.load(r)["data"]["user"]
    seen, repos = set(), []
    for n in u["pinnedItems"]["nodes"] + u["repositories"]["nodes"]:
        if n and n["name"].lower() != login.lower() and n["name"] not in seen:
            seen.add(n["name"])
            repos.append(n)
    return repos[:MAX]


def load(w):
    with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
        raw = f.read()
    t = TTFont(io.BytesIO(base64.b64decode(raw)))
    return raw, t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm


RAW4, CMAP, HMTX, UPM = load("400")
RAW7, _, _, _ = load("700")


def width(text, size):
    return sum(HMTX[CMAP.get(ord(ch), CMAP[32])][0] for ch in text) / UPM * size * 1.03


def wrap(text, size, maxw, limit):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if width(trial, size) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    if len(lines) > limit:
        lines = lines[:limit]
        while width(lines[-1] + "...", size) > maxw and " " in lines[-1]:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] += "..."
    return lines


def ascii_only(s):
    return "".join(ch if 32 <= ord(ch) < 127 else "" for ch in (s or "")).strip()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


def card(repo, theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    css = (f"@font-face{{font-family:'Google Sans';font-weight:400;src:url(data:font/ttf;base64,{RAW4}) format('truetype')}}"
           f"@font-face{{font-family:'Google Sans';font-weight:700;src:url(data:font/ttf;base64,{RAW7}) format('truetype')}}")
    desc = ascii_only(repo["description"]) or "No description yet."
    lines = wrap(desc, 12, W - 40, 3)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<defs><style>{css}.card .box{{fill:transparent;stroke:{c["border"]};transition:stroke .2s}}'
           f'.card:hover .box{{stroke:{c["hover"]}}}</style></defs>',
           '<g class="card">',
           f'<rect class="box" x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS}"/>',
           f'<text x="20" y="36" {FF} font-size="15" font-weight="700" fill="{c["title"]}">{esc(ascii_only(repo["name"]))}</text>']
    for i, ln in enumerate(lines):
        out.append(f'<text x="20" y="{62 + i * 18}" {FF} font-size="12" font-weight="400" fill="{c["body"]}">{esc(ln)}</text>')
    x = 20
    lang = repo["primaryLanguage"]
    if lang:
        out.append(f'<circle cx="{x + 5}" cy="{H - 24}" r="5" fill="{lang["color"] or "#8b949e"}"/>')
        out.append(f'<text x="{x + 16}" y="{H - 20}" {FF} font-size="11" font-weight="400" fill="{c["meta"]}">{esc(ascii_only(lang["name"]))}</text>')
        x += 16 + width(ascii_only(lang["name"]), 11) + 18
    out.append(f'<text x="{x}" y="{H - 20}" {FF} font-size="11" font-weight="400" fill="{c["meta"]}">'
               f'Stars {repo["stargazerCount"]:,}   Forks {repo["forkCount"]:,}</text>')
    out.append("</g></svg>")
    return "\n".join(out)


def block(repos):
    if not repos:
        return "Projects appear here after the first automatic update."
    cells = []
    for i, r in enumerate(repos, 1):
        cells.append(f'<a href="{r["url"]}"><picture>\n'
                     f'  <source media="(prefers-color-scheme: dark)" srcset="assets/project-{i}-dark.svg">\n'
                     f'  <source media="(prefers-color-scheme: light)" srcset="assets/project-{i}-light.svg">\n'
                     f'  <img src="assets/project-{i}-light.svg" alt="{esc(ascii_only(r["name"]))}" width="{W}">\n'
                     f'</picture></a>')
    rows = ["&nbsp;\n".join(cells[i:i + 3]) for i in range(0, len(cells), 3)]
    return "<p>\n" + "\n<br>\n".join(rows) + "\n</p>"


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER")
    token = os.environ.get("GITHUB_TOKEN")
    repos = fetch(login, token) if login and token else []
    os.makedirs(ASSETS, exist_ok=True)
    for i, r in enumerate(repos, 1):
        for theme in THEMES:
            with open(os.path.join(ASSETS, f"project-{i}-{theme}.svg"), "w", encoding="utf-8") as f:
                f.write(card(r, theme))
    with open(README, encoding="utf-8") as f:
        text = f.read()
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: f"{START}\n{block(repos)}\n{END}", text, flags=re.S)
    with open(README, "w", encoding="utf-8") as f:
        f.write(new)
    print("wrote", len(repos), "project cards")


if __name__ == "__main__":
    main()
