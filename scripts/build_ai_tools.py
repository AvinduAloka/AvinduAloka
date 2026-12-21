"""Builds assets/aitools-light.svg and assets/aitools-dark.svg: the AI tools icon row (icons only).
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
    """Icons only: one left-aligned row, no tiles and no text."""
    c = THEMES[theme]
    SIZE, STEP, PAD_X, PAD_Y = 40, 96, 4, 8
    W = PAD_X * 2 + (len(TOOLS) - 1) * STEP + SIZE
    H = PAD_Y * 2 + SIZE
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    for i, (name, title, desc, brand) in enumerate(TOOLS):
        out.append(icon(name, brand or c["icon"], PAD_X + i * STEP, PAD_Y, SIZE))
        if i < len(TOOLS) - 1:  # thin vertical divider between icons
            x = PAD_X + i * STEP + SIZE + (STEP - SIZE) / 2
            out.append(f'<line x1="{x}" y1="{PAD_Y + 6}" x2="{x}" y2="{PAD_Y + SIZE - 6}" '
                       f'stroke="{c["border"]}" stroke-width="1"/>')
    out.append("</svg>")
    return "\n".join(x for x in out if x)


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(ASSETS, f"aitools-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(build(theme))
    print("wrote AI tools grid")
