import html, os, re
games = {}
for root, _, files in sorted(os.walk("_site")):
    parts = os.path.relpath(root, "_site").split(os.sep)
    if len(parts) == 3 and parts[2] == "Rules":
        game = parts[1].replace("_", " ")
        for f in sorted(files):
            if f.endswith(".html"):
                path = os.path.join(root, f)
                rel = "/".join(parts + [f])
                text = open(path, encoding="utf-8", errors="ignore").read()
                m = re.search(r"<title>(.*?)</title>", text, re.I | re.S)
                label = html.unescape(m.group(1).strip()) if m else f
                games.setdefault(game, []).append((label, rel))
items = []
for game, links in sorted(games.items()):
    sub = "".join(f'<li><a href="{u}">{html.escape(t)}</a></li>' for t, u in links)
    items.append(f"<li><strong>{html.escape(game)}</strong><ul>{sub}</ul></li>")
page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Card Game Rulebooks</title></head>
<body>
<h1>Card Game Rulebooks</h1>
<p>Here is where I will be putting links to card game rulebooks, as I work on them</p>
<ul>{"".join(items)}</ul></body></html>"""
open("_site/index.html", "w", encoding="utf-8").write(page)
