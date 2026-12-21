"""Builds assets/footer-light.svg and -dark.svg: a right-aligned line  PROFILE VIEWS n | FOLLOWERS n | (c) year name.

Usage:
    python scripts/build_footer.py            # reads GITHUB_TOKEN and GITHUB_REPOSITORY_OWNER
    python scripts/build_footer.py <login>

Followers come from the GitHub API. The view count is read from the hits.sh counter that the README
loads as a hidden 1x1 image. With no token, the numbers show "-" so nothing is ever invented.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
OWNER_NAME = "Avindu Aloka"
W, H = 816, 28

THEMES = {
    "dark": dict(label="#9198a1", value="#f0f6fc", sep="#484f58"),
    "light": dict(label="#59636e", value="#1f2328", sep="#afb8c1"),
}


def get(url, **kw):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-footer", **kw.get("headers", {})},
                                 data=kw.get("data"))
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def followers(login, token):
    q = 'query($login:String!){user(login:$login){followers{totalCount}}}'
    body = json.dumps({"query": q, "variables": {"login": login}}).encode()
    out = get("https://api.github.com/graphql", data=body,
              headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    return f"{json.loads(out)['data']['user']['followers']['totalCount']:,}"


def views(login):
    svg = get(f"https://hits.sh/github.com/{login}.svg?style=for-the-badge&label=PROFILE%20VIEWS")
    m = re.search(r'aria-label="PROFILE VIEWS: ([\d,]+)"', svg)
    return m.group(1) if m else "-"


def font_css():
    css = ""
    for w in ("500", "700"):
        with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
            css += (f"@font-face{{font-family:'Google Sans';font-weight:{w};"
                    f"src:url(data:font/ttf;base64,{f.read()}) format('truetype')}}")
    return css


def build(v, f, theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    sep = f'<tspan fill="{c["sep"]}" font-weight="500">   |   </tspan>'
    def item(label, value):
        return (f'<tspan fill="{c["label"]}" font-weight="500" letter-spacing="1" font-size="9">{label}</tspan>'
                f'<tspan fill="{c["value"]}" font-weight="700" font-size="11">   {value}</tspan>')
    year = dt.date.today().year
    line = (item("PROFILE VIEWS", v) + sep + item("FOLLOWERS", f) + sep +
            f'<tspan fill="{c["label"]}" font-weight="500" font-size="11">©</tspan>'
            f'<tspan fill="{c["label"]}" font-weight="500" font-size="10">  {year}  {OWNER_NAME}</tspan>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs><style>{font_css()}</style></defs>'
            f'<text x="{W - 4}" y="19" {FF} text-anchor="end" xml:space="preserve">{line}</text></svg>')


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER")
    token = os.environ.get("GITHUB_TOKEN")
    if login and token:
        v, f = views(login), followers(login, token)
    else:
        v, f = "-", "-"
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(ASSETS, f"footer-{theme}.svg"), "w", encoding="utf-8") as fh:
            fh.write(build(v, f, theme))
    print("wrote footer", "(live data)" if login and token else "(empty state)")


if __name__ == "__main__":
    main()
