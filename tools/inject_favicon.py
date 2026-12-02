# -*- coding: utf-8 -*-
"""把生成好的 favicon 以 base64 data URI 内联进 template.html（保持单文件自包含）。"""

import base64
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(REPO, "CoinDozer-build", "template.html")
B64_DIR = os.path.join(REPO, "CoinDozer-build")

b64_64 = open(os.path.join(B64_DIR, "favicon-64.b64.txt"), encoding="ascii").read().strip()
b64_180 = base64.b64encode(open(os.path.join(B64_DIR, "favicon-180.png"), "rb").read()).decode("ascii")

html = open(TPL, encoding="utf-8").read()

start = "<!-- favicon: 金币+星形，inline base64，保持单文件自包含 -->"
end = "<!-- /favicon -->"
html = re.sub(re.escape(start) + r"[\s\S]*?" + re.escape(end) + r"\n?", "", html)

block = (
    start + "\n"
    '<link rel="icon" type="image/png" sizes="64x64" href="data:image/png;base64,' + b64_64 + '">\n'
    '<link rel="shortcut icon" type="image/png" href="data:image/png;base64,' + b64_64 + '">\n'
    '<link rel="apple-touch-icon" sizes="180x180" href="data:image/png;base64,' + b64_180 + '">\n'
    + end + "\n"
)

anchor = '<meta name="theme-color" content="#080d14" />\n'
if anchor not in html:
    raise SystemExit("找不到 theme-color 锚点，template 结构变了")

html = html.replace(anchor, anchor + block, 1)
open(TPL, "w", encoding="utf-8", newline="\n").write(html)
print("ok, template size", len(html))
