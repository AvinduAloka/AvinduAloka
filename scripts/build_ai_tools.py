"""Builds assets/aitools-light.svg and assets/aitools-dark.svg: the AI tools grid (same design as the stack grid).
Edit TOOLS to add or remove a tool (put its icon in scripts/icons/ as ai_<name>.svg), then run:
    python scripts/build_ai_tools.py
"""
import base64
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

# icon, title, short description, brand colour (None = use the theme text colour)
TOOLS = [
    ("claudecode", "Claude Code", "AI coding agent in the terminal", "#d97757"),
    ("opencode", "OpenCode", "Open-source AI coding agent", None),
    ("antigravity", "Antigravity", "Agent-first AI development", "#4285f4"),
    ("githubcopilot", "GitHub Copilot", "AI pair programmer", None),
    ("cursor", "Cursor", "AI-first code editor", None),
]

COLS, TILE_W, TILE_H, GAP, PAD, RADIUS = 3, 250, 68, 12, 20, 4
THEMES = {
    "dark": dict(border="#30363d", hover="#ffffff", title="#f0f6fc", kind="#9198a1", icon="#f0f6fc"),
    "light": dict(border="#d0d7de", hover="#1f2328", title="#1f2328", kind="#59636e", icon="#1f2328"),
}


def font_css():
    css = ""
    for w in ("500", "700"):
        with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
            css += (f"@font-face{{font-family:'Google Sans';font-weight:{w};"
                    f"src:url(data:font/ttf;base64,{f.read()}) format('truetype')}}")
    return css


def icon(name, color, x, y, size):
    with open(os.path.join(ROOT, "scripts", "icons", f"ai_{name}.svg"), encoding="utf-8") as f:
        svg = f.read()
    svg = svg.replace("currentColor", color)
    svg = re.sub(r'\s(width|height|style)="[^"]*"', "", svg, count=3)
    svg = svg.replace("<svg ", '<svg width="24" height="24" ', 1)
    data = base64.b64encode(svg.encode()).decode()
    return f'<image x="{x}" y="{y}" width="{size}" height="{size}" href="data:image/svg+xml;base64,{data}"/>'


def build(theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    rows = -(-len(TOOLS) // COLS)
    W = PAD * 2 + COLS * TILE_W + (COLS - 1) * GAP
    H = PAD * 2 + rows * TILE_H + (rows - 1) * GAP
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<defs><style>{font_css()}.tile{{fill:transparent;stroke:{c["border"]};transition:stroke .2s}}'
           f'.tile:hover{{stroke:{c["hover"]}}}</style></defs>']
    for i, (name, title, desc, brand) in enumerate(TOOLS):
        r, col = divmod(i, COLS)
        x, y = PAD + col * (TILE_W + GAP), PAD + r * (TILE_H + GAP)
        out.append(f'<rect class="tile" x="{x}" y="{y}" width="{TILE_W}" height="{TILE_H}" rx="{RADIUS}"/>')
        out.append(icon(name, brand or c["icon"], x + 18, y + 22, 24))
        out.append(f'<text x="{x + 56}" y="{y + 31}" {FF} font-size="15" font-weight="700" fill="{c["title"]}">{title}</text>')
        out.append(f'<text x="{x + 56}" y="{y + 50}" {FF} font-size="12" font-weight="500" fill="{c["kind"]}">{desc}</text>')
        out.append(f'<text x="{x + TILE_W - 14}" y="{y + 24}" {FF} font-size="11" font-weight="500" '
                   f'fill="{c["kind"]}" opacity=".55" text-anchor="end">{i + 1:02d}</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(ASSETS, f"aitools-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(build(theme))
    print("wrote AI tools grid")
