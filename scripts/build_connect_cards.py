"""Builds one clickable-card SVG per contact: assets/connect-<key>-light.svg and -dark.svg.

Edit CONTACTS, then run:  python scripts/build_connect_cards.py
The links themselves live in README.md (an image inside a link opens the link).
Hover colours work when an SVG is opened directly; GitHub README images do not react to hover.
"""
import base64
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
RADIUS = 4
W, H = 260, 68

# key, label, value, icon file, brand colour (None = follows the theme text colour)
CONTACTS = [
    ("email", "Email", "avindualoka2021@gmail.com", "si_gmail", "#EA4335"),
    ("linkedin", "LinkedIn", "in/avindualoka", "si_linkedin", "#0A66C2"),
    ("x", "X", "@avindualoka29", "si_x", None),
    ("facebook", "Facebook", "Avindu Aloka", "si_facebook", "#1877F2"),
    ("whatsapp", "WhatsApp", "Message me directly", "si_whatsapp", "#25D366"),
]

THEMES = {
    "dark": dict(border="#30363d", hover="#ffffff", title="#f0f6fc", value="#9198a1", text="#f0f6fc"),
    "light": dict(border="#d0d7de", hover="#1f2328", title="#1f2328", value="#59636e", text="#1f2328"),
}


def font_css():
    css = ""
    for w in ("500", "700"):
        with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
            css += (f"@font-face{{font-family:'Google Sans';font-weight:{w};"
                    f"src:url(data:font/ttf;base64,{f.read()}) format('truetype')}}")
    return css


def icon(name, color, x, y, size):
    with open(os.path.join(ROOT, "scripts", "icons", f"{name}.svg"), encoding="utf-8") as f:
        svg = f.read()
    svg = re.sub(r"<svg ", f'<svg fill="{color}" ', svg, count=1)
    data = base64.b64encode(svg.encode()).decode()
    return f'<image x="{x}" y="{y}" width="{size}" height="{size}" href="data:image/svg+xml;base64,{data}"/>'


def build(label, value, icon_name, brand, theme):
    c = THEMES[theme]
    color = brand or c["text"]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs><style>{font_css()}
.card .box{{fill:transparent;stroke:{c["border"]};transition:stroke .2s}}
.card .val{{fill:{c["value"]};transition:fill .2s}}
.card:hover .box{{stroke:{c["hover"]}}}
.card:hover .val{{fill:{color}}}
</style></defs>
<g class="card">
<rect class="box" x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{RADIUS}"/>
{icon(icon_name, color, 20, 22, 24)}
<text x="58" y="31" {FF} font-size="15" font-weight="700" fill="{c["title"]}">{label}</text>
<text class="val" x="58" y="50" {FF} font-size="12" font-weight="500">{value}</text>
</g>
</svg>'''


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    for key, label, value, icon_name, brand in CONTACTS:
        for theme in THEMES:
            path = os.path.join(ASSETS, f"connect-{key}-{theme}.svg")
            with open(path, "w", encoding="utf-8") as f:
                f.write(build(label, value, icon_name, brand, theme))
    print("wrote", len(CONTACTS) * len(THEMES), "cards")
