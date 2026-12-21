"""Builds assets/stack-light.svg and assets/stack-dark.svg: a grid of the languages and frameworks I use.

Add or reorder tiles in ITEMS, then run:  python scripts/build_stack_grid.py
Each icon is an SVG in scripts/icons/<name>.svg (Devicon set).
"""
import base64
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# (icon file, title, kind)  -> added one by one, in this order
ITEMS = [
    ("csharp", "C#", "Language"),
    ("php", "PHP", "Language"),
    ("javascript", "JavaScript", "Language"),
    ("typescript", "TypeScript", "Language"),
    ("python", "Python", "Language"),
    ("html5", "HTML5", "Markup"),
    ("css3", "CSS3", "Styling"),
    ("dotnetcore", "ASP.NET Core", "Framework"),
    ("laravel", "Laravel", "Framework"),
    ("fastapi", "FastAPI", "Framework"),
    ("react", "React.js", "Framework"),
    ("tailwindcss", "Tailwind CSS", "Framework"),
]

COLS = 3
TILE_W, TILE_H, GAP, PAD = 250, 68, 12, 20
RADIUS = 4

THEMES = {
    "dark": dict(border="#30363d", hover="#ffffff", title="#f0f6fc", kind="#9198a1", num="#484f58"),
    "light": dict(border="#d0d7de", hover="#1f2328", title="#1f2328", kind="#59636e", num="#afb8c1"),
}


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


def build(theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    rows = -(-len(ITEMS) // COLS)
    W = PAD * 2 + COLS * TILE_W + (COLS - 1) * GAP
    H = PAD * 2 + rows * TILE_H + (rows - 1) * GAP
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<defs><style>{font_css()}'
           f'.tile{{fill:transparent;stroke:{c["border"]};transition:stroke .2s}}'
           f'.tile:hover{{stroke:{c["hover"]}}}</style></defs>']
    for i, (name, title, kind) in enumerate(ITEMS):
        r, col = divmod(i, COLS)
        x = PAD + col * (TILE_W + GAP)
        y = PAD + r * (TILE_H + GAP)
        out.append(f'<rect class="tile" x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" rx="{RADIUS}"/>')
        out.append(icon(name, x + 18, y + 22, 24))
        out.append(f'<text x="{x + 56}" y="{y + 31}" {FF} font-size="15" font-weight="700" fill="{c["title"]}">{title}</text>')
        out.append(f'<text x="{x + 56}" y="{y + 50}" {FF} font-size="12" font-weight="500" fill="{c["kind"]}">{kind}</text>')
        out.append(f'<text x="{x + TILE_W - 14}" y="{y + 24}" {FF} font-size="11" font-weight="500" '
                   f'fill="{c["num"]}" text-anchor="end">{i + 1:02d}</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        path = os.path.join(ASSETS, f"stack-{theme}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(build(theme))
        print("wrote", path)
