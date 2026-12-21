"""Builds assets/about-light.svg and -dark.svg: the magazine-style About Me (drop cap + newspaper columns, no borders).

Edit LEAD and BODY below (plain ASCII only), then run:  python scripts/build_about.py
"""
import base64
import io
import os

from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

LEAD = ("I am a Software Engineer from Sri Lanka who enjoys building software, exploring new technologies and "
        "solving real-world problems through code. I work mostly in C# and the .NET ecosystem, alongside Laravel, "
        "React and FastAPI, and I am happiest when a piece of software makes someone's everyday work simpler. "
        "My days are spent between backend systems, user interfaces and the data that connects them, and I enjoy "
        "every layer of that stack.")

BODY = [
    "My interests cover both full-stack application development and artificial intelligence. I design backend "
    "systems, build user-friendly interfaces and integrate intelligent features into practical applications, from "
    "the database and API layer through to the screen the user actually sees.",
    "I am especially interested in AI-powered business solutions and automation. That means applications that "
    "understand business data and give useful, context-aware answers, built on large language models, "
    "retrieval-augmented generation and vector search, and workflows that remove repetitive work so everyday "
    "processes become faster and more efficient.",
    "I build enterprise software such as ERP, point-of-sale, inventory and business management systems. I aim for "
    "reliable, scalable applications with a clear structure that can grow with the business.",
    "I keep learning. Right now that means advanced AI engineering and LLM application development, RAG "
    "architectures and semantic search, AI agents, DevOps with Docker and CI/CD, and software architecture and "
    "performance optimization.",
    "I believe good software is not just about writing code. It is about understanding problems, finding the right "
    "solutions and continuously improving the way things work.",
]

W = 888
FS, LH = 10, 16          # body font size (px, shown 1:1 at 888px page width), line height
CAP_FS = 52              # drop cap font size
COLS, GAP = 3, 32
THEMES = {"dark": dict(text="#c9d1d9", cap="#f0f6fc"), "light": dict(text="#3d444d", cap="#1f2328")}


def load(w):
    with open(os.path.join(ROOT, "scripts", "fonts", f"google-sans-{w}.b64")) as f:
        raw = f.read()
    ttf = TTFont(io.BytesIO(base64.b64decode(raw)))
    return raw, ttf.getBestCmap(), ttf["hmtx"], ttf["head"].unitsPerEm


RAW400, CMAP, HMTX, UPM = load("400")
RAW700, CMAP7, HMTX7, _ = load("400")


def width(text, size=FS):
    return sum(HMTX[CMAP[ord(ch)]][0] for ch in text) / UPM * size * 1.02   # small safety margin


def wrap(text, widths):
    """Greedy wrap; widths is a list of line widths, the last one repeats."""
    lines, cur, i = [], "", 0
    for word in text.split():
        trial = (cur + " " + word).strip()
        if width(trial) <= widths[min(i, len(widths) - 1)]:
            cur = trial
        else:
            lines.append(cur)
            cur, i = word, i + 1
    lines.append(cur)
    return lines


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


def build(theme):
    c = THEMES[theme]
    FF = "font-family=\"'Google Sans','Product Sans',Helvetica,Arial,sans-serif\""
    cap_w = HMTX7[CMAP7[ord("I")]][0] / UPM * CAP_FS + 14
    # --- lead paragraph: drop cap "I", text wraps beside it for the first 3 lines
    first = LEAD[1:].strip()
    LEAD_W = W
    lead_lines = wrap(first, [LEAD_W - cap_w] * 3 + [LEAD_W])
    lead_h = max(len(lead_lines) * LH, 13 + 2 * LH + 8)
    cap_size_h = round(CAP_FS * 0.72)
    out = [f'<text x="0" y="{13 + 2 * LH}" {FF} font-size="{CAP_FS}" font-weight="400" fill="{c["cap"]}">I</text>']
    for i, ln in enumerate(lead_lines):
        x = cap_w if i < 3 else 0
        out.append(f'<text x="{x:.0f}" y="{LH * i + 13}" {FF} font-size="{FS}" font-weight="400" fill="{c["text"]}">{esc(ln)}</text>')
    # --- body: one article flowed over newspaper columns
    col_w = (W - GAP * (COLS - 1)) / COLS
    all_lines = []
    for p in BODY:
        all_lines += wrap(p, [col_w]) + [""]
    all_lines.pop()
    per_col = -(-len(all_lines) // COLS)
    top = lead_h + 22
    for n, ln in enumerate(all_lines):
        col, row = divmod(n, per_col)
        if not ln or (row == 0 and not ln):
            continue
        x = col * (col_w + GAP)
        out.append(f'<text x="{x:.0f}" y="{top + row * LH + 13}" {FF} font-size="{FS}" font-weight="400" fill="{c["text"]}">{esc(ln)}</text>')
    height = top + per_col * LH + 6
    css = (f"@font-face{{font-family:'Google Sans';font-weight:400;src:url(data:font/ttf;base64,{RAW400}) format('truetype')}}"
           f"")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}">'
            f'<defs><style>{css}</style></defs>' + "\n".join(out) + "</svg>")


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(ASSETS, f"about-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(build(theme))
    print("wrote about cards")
