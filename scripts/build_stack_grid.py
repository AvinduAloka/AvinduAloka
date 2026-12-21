"""Builds assets/stack-light.svg and assets/stack-dark.svg: the languages and frameworks grid, with real GitHub data.

- Languages show their share of the code in your public repositories (from the GitHub API).
- Frameworks show in how many of your public repositories they were found (Laravel, React, Tailwind CSS, FastAPI
  from composer.json / package.json / requirements.txt / pyproject.toml, and .NET from a .sln or .csproj file).
- Languages and frameworks are sorted by that real usage. With no token nothing is invented: tiles just show
  "Language" or "Framework".

Add or reorder tiles in ITEMS, put the icon in scripts/icons/, then run:
    python scripts/build_stack_grid.py            # reads GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER
    python scripts/build_stack_grid.py <login>
"""
import base64
import collections
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# icon file, title, kind, key used to look the item up in the GitHub data
ITEMS = [
    ("csharp", "C#", "Language", "C#"),
    ("php", "PHP", "Language", "PHP"),
    ("javascript", "JavaScript", "Language", "JavaScript"),
    ("typescript", "TypeScript", "Language", "TypeScript"),
    ("python", "Python", "Language", "Python"),
    ("html5", "HTML5", "Language", "HTML"),
    ("css3", "CSS3", "Language", "CSS"),
    ("dotnetcore", "ASP.NET Core", "Framework", "dotnet"),
    ("laravel", "Laravel", "Framework", "laravel"),
    ("fastapi", "FastAPI", "Framework", "fastapi"),
    ("react", "React.js", "Framework", "react"),
    ("tailwindcss", "Tailwind CSS", "Framework", "tailwind"),
]

COLS = 3
TILE_W, TILE_H, GAP, PAD = 250, 68, 12, 20
RADIUS = 4

THEMES = {
    "dark": dict(border="#30363d", hover="#ffffff", title="#f0f6fc", kind="#9198a1", num="#484f58"),
    "light": dict(border="#d0d7de", hover="#1f2328", title="#1f2328", kind="#59636e", num="#afb8c1"),
}

QUERY = """
query($login:String!){
  user(login:$login){
    repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false){
      nodes{
        name
        languages(first:15){ edges{ size node{ name } } }
        composer: object(expression:"HEAD:composer.json"){ ... on Blob{ text } }
        pkg: object(expression:"HEAD:package.json"){ ... on Blob{ text } }
        req: object(expression:"HEAD:requirements.txt"){ ... on Blob{ text } }
        pyproject: object(expression:"HEAD:pyproject.toml"){ ... on Blob{ text } }
        root: object(expression:"HEAD:"){ ... on Tree{ entries{ name } } }
      }
    }
  }
}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-stack"})
    with urllib.request.urlopen(req, timeout=60) as r:
        nodes = json.load(r)["data"]["user"]["repositories"]["nodes"]
    sizes, found = collections.Counter(), collections.Counter()
    for n in nodes:
        if n["name"].lower() == login.lower():
            continue
        for e in n["languages"]["edges"]:
            sizes[e["node"]["name"]] += e["size"]
        text = lambda k: ((n.get(k) or {}).get("text") or "").lower()
        names = [e["name"].lower() for e in ((n.get("root") or {}).get("entries") or [])]
        if "laravel/framework" in text("composer"):
            found["laravel"] += 1
        if '"react"' in text("pkg"):
            found["react"] += 1
        if "tailwindcss" in text("pkg"):
            found["tailwind"] += 1
        if "fastapi" in text("req") or "fastapi" in text("pyproject"):
            found["fastapi"] += 1
        if any(x.endswith((".sln", ".csproj")) for x in names):
            found["dotnet"] += 1
    total = sum(sizes.values()) or 1
    return {k: v / total * 100 for k, v in sizes.items()}, found


def font_css():
    css = ""
    for w in ("500", "700"):
        with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
            css += (f"@font-face{{font-family:'Google Sans';font-weight:{w};"
                    f"src:url(data:font/ttf;base64,{f.read()}) format('truetype')}}")
    return css


def icon(name, x, y, size):
    with open(os.path.join(ROOT, "scripts", "icons", f"{name}.svg"), "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return (f'<image x="{x}" y="{y}" width="{size}" height="{size}" '
            f'href="data:image/svg+xml;base64,{data}"/>')


def ordered(live_data):
    """Sort by real usage when we have it; otherwise keep the order written in ITEMS."""
    if not live_data:
        return [(i, None) for i in ITEMS]
    pct, found = live_data
    langs = sorted((i for i in ITEMS if i[2] == "Language"), key=lambda i: -pct.get(i[3], 0))
    frames = sorted((i for i in ITEMS if i[2] == "Framework"), key=lambda i: -found.get(i[3], 0))
    out = [(i, pct.get(i[3], 0)) for i in langs] + [(i, found.get(i[3], 0)) for i in frames]
    return out


def kind_text(item, value, live):
    kind = item[2]
    if not live:
        return kind
    if kind == "Language":
        return f"Language - {value:.1f}% of my code" if value else "Language - not on GitHub yet"
    return f"Framework - {value} repo{'s' if value != 1 else ''}" if value else "Framework - not on GitHub yet"


def build(theme, live_data):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    rows_data = ordered(live_data)
    rows = -(-len(rows_data) // COLS)
    W = PAD * 2 + COLS * TILE_W + (COLS - 1) * GAP
    H = PAD * 2 + rows * TILE_H + (rows - 1) * GAP
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<defs><style>{font_css()}'
           f'.tile{{fill:transparent;stroke:{c["border"]};transition:stroke .2s}}'
           f'.tile:hover{{stroke:{c["hover"]}}}</style></defs>']
    for i, (item, value) in enumerate(rows_data):
        name, title = item[0], item[1]
        r, col = divmod(i, COLS)
        x = PAD + col * (TILE_W + GAP)
        y = PAD + r * (TILE_H + GAP)
        out.append(f'<rect class="tile" x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" rx="{RADIUS}"/>')
        out.append(icon(name, x + 18, y + 22, 24))
        out.append(f'<text x="{x + 56}" y="{y + 31}" {FF} font-size="15" font-weight="700" fill="{c["title"]}">{title}</text>')
        out.append(f'<text x="{x + 56}" y="{y + 50}" {FF} font-size="12" font-weight="500" fill="{c["kind"]}">'
                   f'{kind_text(item, value, bool(live_data))}</text>')
        out.append(f'<text x="{x + TILE_W - 14}" y="{y + 24}" {FF} font-size="11" font-weight="500" '
                   f'fill="{c["num"]}" text-anchor="end">{i + 1:02d}</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER")
    token = os.environ.get("GITHUB_TOKEN")
    data = fetch(login, token) if login and token else None
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(ASSETS, f"stack-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(build(theme, data))
    print("wrote stack grid", "(live data)" if data else "(empty state)")
