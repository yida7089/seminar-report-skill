from html import escape
from pathlib import Path
import sys

from markdown_it import MarkdownIt

report = Path(sys.argv[1])
content = report.read_text(encoding="utf-8-sig")
body = MarkdownIt("commonmark", {"html": False}).render(content)
title = "每日招聘检查"
document = f"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<style>
body {{max-width:800px;margin:30px auto;padding:0 20px 40px;color:#19251f;
font:16px/1.8 "Microsoft YaHei",sans-serif;background:#fafbf9}}
a {{color:#135947;overflow-wrap:anywhere}}
h1,h2,h3 {{line-height:1.4}} li {{margin:10px 0}}
</style>
{body}
</html>"""
report.with_suffix(".html").write_text(document, encoding="utf-8")
(report.parent / "latest.md").write_text(content, encoding="utf-8")
(report.parent / "latest.html").write_text(document, encoding="utf-8")
