"""Adds ?v=<timestamp> to the auto-updated images in README.md so GitHub shows the newest version
instead of a cached copy. Run after the cards are rebuilt (the workflow does this)."""
import datetime as dt
import os
import re

README = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "README.md")
PATTERN = re.compile(r"(assets/(?:activity|footer|timeline|stack)-(?:dark|light)\.svg)(\?v=\d+)?")

with open(README, encoding="utf-8") as f:
    text = f.read()
stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
new = PATTERN.sub(lambda m: f"{m.group(1)}?v={stamp}", text)
if new != text:
    with open(README, "w", encoding="utf-8") as f:
        f.write(new)
print("cache stamp", stamp)
