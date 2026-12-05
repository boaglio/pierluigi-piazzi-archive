#!/usr/bin/env python3
"""Build README.md (pt-BR), README.en.md, docs/index.html (pt-BR) and docs/en.html
from data/videos.tsv. Offline: run scripts/fetch.py refresh first to update the data."""
import csv
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://boaglio.github.io/pierluigi-piazzi-archive/"
WIKI = "https://pt.wikipedia.org/wiki/Pierluigi_Piazzi"
WIKI_FILE = "https://pt.wikipedia.org/wiki/Ficheiro:Pierluigi_Piazzi.jpg"
PHOTO = "https://upload.wikimedia.org/wikipedia/pt/6/6c/Pierluigi_Piazzi.jpg"
BOOKS = "https://www.amazon.com.br/stores/author/B07GNB1JKK/allbooks"
LONG_SEC = 20 * 60  # videos this long or longer go in the "long" list
NT = 'target="_blank" rel="noopener noreferrer"'

TXT = {
    "pt": dict(
        readme="README.md", page="index.html", html_lang="pt-BR", sep=".",
        title="Pierluigi Piazzi (Prof. Pier) — Acervo no YouTube",
        photo="Foto", wiki="Biografia na Wikipédia", books="Livros dele na Amazon",
        site="Ver como página web", other_readme="README.en.md", other_page="en.html",
        intro="Vídeos no YouTube com <b>Pierluigi Piazzi</b> (1943–2015): palestras, entrevistas, "
              "participações em TV e rádio e trechos delas. Cada lista vai do <b>mais antigo ao mais "
              "recente</b>, pela data de publicação no YouTube.",
        total="Total: <b>{n} vídeos</b>. Clique na miniatura ou no título para assistir em uma nova aba.",
        long="Vídeos longos", longd="20 min ou mais", short="Vídeos curtos", shortd="menos de 20 min",
        stats_note="Visualizações e curtidas coletadas em {d}. “n/d” = o YouTube não informa as "
                   "visualizações desse vídeo; “oculto” = quem publicou escondeu as curtidas.",
        date_note="As datas são de publicação no YouTube, não necessariamente da gravação (muitos vídeos "
                  "foram publicados após a morte dele, em 2015). Várias palestras foram republicadas "
                  "por canais diferentes; todas as cópias foram mantidas.",
        cols=("#", "Foto", "Vídeo", "Data", "Visualizações / Curtidas"),
        views="visualizações", likes="curtidas", na="n/d", hidden="oculto",
        date=lambda d: f"{d[6:]}/{d[4:6]}/{d[:4]}"),
    "en": dict(
        readme="README.en.md", page="en.html", html_lang="en", sep=",",
        title="Pierluigi Piazzi (Prof. Pier) — YouTube Archive",
        photo="Photo", wiki="Biography on Wikipedia", books="His books on Amazon",
        site="View as a web page", other_readme="README.md", other_page="index.html",
        intro="Videos on YouTube featuring <b>Pierluigi Piazzi</b> (1943–2015): lectures, interviews, "
              "TV and radio appearances, and clips from them. Each list goes from <b>oldest to "
              "newest</b> by YouTube publish date.",
        total="Total: <b>{n} videos</b>. Click a thumbnail or title to watch in a new tab.",
        long="Long videos", longd="20 min or more", short="Short videos", shortd="under 20 min",
        stats_note="View and like counts were collected on {d}. “n/a” means YouTube doesn't report "
                   "views for that video; “hidden” means the uploader hid the like count.",
        date_note="Dates are when the video was published on YouTube, not necessarily when it was "
                  "recorded (many were uploaded after his death in 2015). Several talks were "
                  "re-uploaded by different channels; all copies are kept.",
        cols=("#", "Photo", "Video", "Date", "Views / Likes"),
        views="views", likes="likes", na="n/a", hidden="hidden",
        date=lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"),
}


def load():
    with open(os.path.join(ROOT, "data", "videos.tsv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    rows.sort(key=lambda r: (r["upload_date"], r["title"]))
    updated = open(os.path.join(ROOT, "data", "updated.txt")).read().strip()
    return rows, updated


def dur(sec):
    s = int(sec or 0)
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def num(v, missing, sep):
    return f"{int(v):,}".replace(",", sep) if v else missing


def nice_date(iso, T):
    return T["date"](iso.replace("-", ""))


def row_html(i, r, T):
    url = f"https://www.youtube.com/watch?v={r['id']}"
    t, c = html.escape(r["title"]), html.escape(r["channel"])
    return (f'<tr><td>{i}</td>'
            f'<td><a href="{url}" {NT}><img src="https://i.ytimg.com/vi/{r["id"]}/mqdefault.jpg" '
            f'width="200" alt="{t}" loading="lazy"></a></td>'
            f'<td><a href="{url}" {NT}><b>{t}</b></a><br><sub>{c} · {dur(r["duration_sec"])}</sub></td>'
            f'<td>{T["date"](r["upload_date"])}</td>'
            f'<td>👁️ {num(r["views"], T["na"], T["sep"])}<br>👍 {num(r["likes"], T["hidden"], T["sep"])}</td></tr>')


def split(rows):
    long_ = [r for r in rows if int(r["duration_sec"] or 0) >= LONG_SEC]
    short = [r for r in rows if int(r["duration_sec"] or 0) < LONG_SEC]
    return long_, short


def readme(rows, updated, T, lang):
    long_, short = split(rows)
    switch = ('🇧🇷 <b>Português</b> &nbsp;|&nbsp; 🇺🇸 <a href="README.en.md">English</a>' if lang == "pt"
              else '🇧🇷 <a href="README.md">Português</a> &nbsp;|&nbsp; 🇺🇸 <b>English</b>')
    site = SITE + ("" if lang == "pt" else "en.html")
    L = ["<!-- Generated by scripts/build.py from data/. Do not edit by hand. -->", "",
         f'<p align="right">{switch}</p>', "", f"# {T['title']}", "",
         f'<p align="center"><a href="{WIKI}" {NT}><img src="{PHOTO}" width="220" alt="Pierluigi Piazzi"></a>'
         f'<br><sub>{T["photo"]}: <a href="{WIKI_FILE}" {NT}>Wikipedia</a></sub></p>', "",
         f'<p align="center">📖 <a href="{WIKI}" {NT}><b>{T["wiki"]}</b></a> &nbsp;·&nbsp; '
         f'📚 <a href="{BOOKS}" {NT}><b>{T["books"]}</b></a> &nbsp;·&nbsp; '
         f'🌐 <a href="{site}" {NT}><b>{T["site"]}</b></a></p>', "",
         T["intro"].replace("<b>", "**").replace("</b>", "**"), "",
         T["total"].format(n=len(rows)).replace("<b>", "**").replace("</b>", "**"), "",
         f'- [{T["long"]} ({T["longd"]})](#long): **{len(long_)}**',
         f'- [{T["short"]} ({T["shortd"]})](#short): **{len(short)}**', "",
         "> " + T["stats_note"].format(d=nice_date(updated, T)), "", "> " + T["date_note"], ""]
    for anchor, heading, items in (("long", T["long"], long_), ("short", T["short"], short)):
        L += [f'<a id="{anchor}"></a>', "", f"## {heading}", "", "<table>",
              "<tr>" + "".join(f"<th>{c}</th>" for c in T["cols"]) + "</tr>"]
        L += [row_html(i, r, T) for i, r in enumerate(items, 1)]
        L += ["</table>", ""]
    return "\n".join(L)


CSS = """
:root{--bg:#faf8f5;--fg:#1f1d1a;--muted:#6b665e;--line:#e6e1d8;--card:#fff;--accent:#9a3412}
@media (prefers-color-scheme:dark){:root{--bg:#161513;--fg:#ece8e1;--muted:#a29c92;--line:#2e2b27;--card:#1f1d1a;--accent:#fb923c}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}
.wrap{max-width:1040px;margin:0 auto;padding:24px 20px 64px}
.lang{text-align:right;font-size:14px}
header{display:flex;gap:28px;align-items:center;margin:16px 0 28px;flex-wrap:wrap}
header img{width:170px;border-radius:12px;display:block}
header figcaption{font-size:12px;color:var(--muted);margin-top:4px}
header figure{margin:0}
h1{font-size:30px;line-height:1.2;margin:0 0 10px}
.links{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
.links a{padding:7px 14px;border:1px solid var(--line);border-radius:999px;background:var(--card);text-decoration:none;font-weight:600;font-size:14px}
.links a:hover{border-color:var(--accent)}
nav.toc{display:flex;gap:12px;flex-wrap:wrap;margin:8px 0 20px}
nav.toc a{font-weight:600}
.note{color:var(--muted);font-size:14px;border-left:3px solid var(--line);padding:2px 12px;margin:8px 0}
h2{margin:40px 0 12px;font-size:22px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
th{font-size:13px;color:var(--muted);font-weight:600;background:var(--bg)}
td:first-child{color:var(--muted);font-variant-numeric:tabular-nums;width:2.5em}
td img{width:200px;max-width:32vw;border-radius:6px;display:block}
td sub{color:var(--muted);font-size:13px;vertical-align:baseline}
td:nth-child(4),td:nth-child(5){white-space:nowrap;font-variant-numeric:tabular-nums;font-size:14px}
td b{font-weight:600}
td a{text-decoration:none}
td a:hover b{text-decoration:underline}
footer{margin-top:40px;color:var(--muted);font-size:13px}
@media (max-width:640px){th:nth-child(1),td:nth-child(1){display:none}h1{font-size:24px}header img{width:120px}}
"""


def page(rows, updated, T, lang):
    long_, short = split(rows)
    switch = ('🇧🇷 <b>Português</b> &nbsp;|&nbsp; 🇺🇸 <a href="en.html">English</a>' if lang == "pt"
              else '🇧🇷 <a href="index.html">Português</a> &nbsp;|&nbsp; 🇺🇸 <b>English</b>')
    readme_url = ("https://github.com/boaglio/pierluigi-piazzi-archive")
    out = [f'<!DOCTYPE html>\n<html lang="{T["html_lang"]}">\n<head>\n<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f'<title>{T["title"]}</title>',
           f'<meta name="description" content="{html.escape(T["intro"].replace("<b>", "").replace("</b>", ""))}">',
           f'<link rel="alternate" hreflang="pt-BR" href="{SITE}">',
           f'<link rel="alternate" hreflang="en" href="{SITE}en.html">',
           f"<style>{CSS}</style>\n</head>\n<body>\n<div class=\"wrap\">",
           "<!-- Generated by scripts/build.py from data/. Do not edit by hand. -->",
           f'<div class="lang">{switch}</div>',
           f'<header><figure><a href="{WIKI}" {NT}><img src="{PHOTO}" alt="Pierluigi Piazzi"></a>'
           f'<figcaption>{T["photo"]}: <a href="{WIKI_FILE}" {NT}>Wikipedia</a></figcaption></figure>',
           f'<div><h1>{T["title"]}</h1><p>{T["intro"]}</p>',
           f'<div class="links"><a href="{WIKI}" {NT}>📖 {T["wiki"]}</a>'
           f'<a href="{BOOKS}" {NT}>📚 {T["books"]}</a></div></div></header>',
           f'<p>{T["total"].format(n=len(rows))}</p>',
           f'<nav class="toc"><a href="#long">{T["long"]} ({T["longd"]}): {len(long_)}</a>'
           f'<a href="#short">{T["short"]} ({T["shortd"]}): {len(short)}</a></nav>',
           f'<p class="note">{T["stats_note"].format(d=nice_date(updated, T))}</p>',
           f'<p class="note">{T["date_note"]}</p>']
    for anchor, heading, items in (("long", T["long"], long_), ("short", T["short"], short)):
        out += [f'<h2 id="{anchor}">{heading}</h2>', "<table>",
                "<tr>" + "".join(f"<th>{c}</th>" for c in T["cols"]) + "</tr>"]
        out += [row_html(i, r, T) for i, r in enumerate(items, 1)]
        out += ["</table>"]
    out += [f'<footer><a href="{readme_url}" {NT}>GitHub</a></footer>', "</div>\n</body>\n</html>\n"]
    return "\n".join(out)


def main():
    rows, updated = load()
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    for lang, T in TXT.items():
        with open(os.path.join(ROOT, T["readme"]), "w", encoding="utf-8") as f:
            f.write(readme(rows, updated, T, lang))
        with open(os.path.join(ROOT, "docs", T["page"]), "w", encoding="utf-8") as f:
            f.write(page(rows, updated, T, lang))
    long_, short = split(rows)
    print(f"{len(rows)} videos ({len(long_)} long, {len(short)} short) -> "
          "README.md, README.en.md, docs/index.html, docs/en.html")


if __name__ == "__main__":
    main()
