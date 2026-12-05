#!/usr/bin/env python3
"""Build README.md (pt-BR), README.en.md, docs/index.html (pt-BR), docs/en.html and one
transcript page per video and language (docs/t/<id>.html, docs/t/<id>.en.html) from data/.
Offline: run scripts/fetch.py first to update the data."""
import csv
import html
import json
import os
import re

import tags as tagmod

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
        cols=("#", "Foto", "Vídeo", "Data", "Visualizações / Curtidas", "Resumo breve", "Resumo",
              "Transcrição"),
        f_search="Buscar por título, canal ou resumo…", f_year="Ano", f_format="Formato",
        f_topic="Assunto", f_clear="Limpar filtros", f_shown="{n} de {t} vídeos", f_none="Nenhum vídeo encontrado.",
        tags_l="Tags",
        read="Ler resumo", open_t="Abrir", watch="Assistir no YouTube", back="Voltar à lista",
        t_title="Transcrição", s_title="Resumo",
        t_note="Transcrição automática gerada pelo YouTube, em português, sem revisão: pode conter erros "
               "e não tem pontuação. Clique num horário para abrir o vídeo naquele ponto.",
        s_note="Resumo escrito com IA a partir da transcrição automática.",
        no_t="Este vídeo não tem legendas no YouTube, então não há transcrição.",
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
        cols=("#", "Photo", "Video", "Date", "Views / Likes", "Brief summary", "Summary",
              "Transcript"),
        f_search="Search by title, channel or summary…", f_year="Year", f_format="Format",
        f_topic="Topic", f_clear="Clear filters", f_shown="{n} of {t} videos", f_none="No videos found.",
        tags_l="Tags",
        read="Read summary", open_t="Open", watch="Watch on YouTube", back="Back to the list",
        t_title="Transcript", s_title="Summary",
        t_note="Automatic YouTube captions in Portuguese (the language of the video), unreviewed: they may "
               "contain errors and have no punctuation. Click a timestamp to open the video at that point.",
        s_note="AI-written summary based on the automatic transcript.",
        no_t="This video has no captions on YouTube, so there is no transcript.",
        views="views", likes="likes", na="n/a", hidden="hidden",
        date=lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"),
}


def load():
    with open(os.path.join(ROOT, "data", "videos.tsv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    rows.sort(key=lambda r: (r["upload_date"], r["title"]))
    updated = open(os.path.join(ROOT, "data", "updated.txt")).read().strip()
    for r in rows:
        sp = os.path.join(ROOT, "data", "summaries", f"{r['id']}.json")
        r["summ"] = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
        tp = os.path.join(ROOT, "data", "transcripts", f"{r['id']}.txt")
        r["transcript"] = open(tp, encoding="utf-8").read() if os.path.exists(tp) else ""
    overrides = tagmod.load_overrides(ROOT)
    for r in rows:
        r["tags"] = tagmod.tags_for(r, overrides)
    return rows, updated


def tag_chips(r, lang, page_base=None):
    """Tag chips: buttons on the list page (page_base None), links to the list elsewhere."""
    out = []
    for t in r["tags"]:
        lbl = html.escape(tagmod.label(t, lang))
        if page_base is None:
            out.append(f'<button type="button" class="tag" data-tag="{t}">{lbl}</button>')
        else:
            out.append(f'<a class="tag" href="{page_base}?tag={t}">{lbl}</a>')
    return '<span class="tags">' + "".join(out) + "</span>"


def tpage(r, lang):
    return f"t/{r['id']}.html" if lang == "pt" else f"t/{r['id']}.en.html"


def paras(text):
    return "".join(f"<p>{html.escape(p.strip())}</p>" for p in text.split("\n\n") if p.strip())


def dur(sec):
    s = int(sec or 0)
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def num(v, missing, sep):
    return f"{int(v):,}".replace(",", sep) if v else missing


def nice_date(iso, T):
    return T["date"](iso.replace("-", ""))


def row_html(i, r, T, lang, base):
    url = f"https://www.youtube.com/watch?v={r['id']}"
    t, c = html.escape(r["title"]), html.escape(r["channel"])
    if base:  # README: tags as plain text
        tagline = "🏷️ " + " · ".join(tagmod.label(x, lang) for x in r["tags"])
        tags_html = f'<br><sub>{html.escape(tagline)}</sub>'
    else:
        tags_html = tag_chips(r, lang)
    return (f'<tr data-tags="{" ".join(r["tags"])}"><td>{i}</td>'
            f'<td><a href="{url}" {NT}><img src="https://i.ytimg.com/vi/{r["id"]}/mqdefault.jpg" '
            f'width="200" alt="{t}" loading="lazy"></a></td>'
            f'<td><a href="{url}" {NT}><b>{t}</b></a><br><sub>{c} · {dur(r["duration_sec"])}</sub>{tags_html}</td>'
            f'<td>{T["date"](r["upload_date"])}</td>'
            f'<td>👁️ {num(r["views"], T["na"], T["sep"])}<br>👍 {num(r["likes"], T["hidden"], T["sep"])}</td>'
            f'<td>{summ_cell(r, lang, "brief")}</td><td>{summ_cell(r, lang, "summary", T, base)}</td>'
            f'<td><a href="{base}{tpage(r, lang)}" {NT}>📄 {T["open_t"]}</a></td></tr>')


def summ_cell(r, lang, kind, T=None, base=""):
    text = r["summ"].get(lang, {}).get(kind, "")
    if not text:
        return "—"
    if kind == "brief":
        return html.escape(text)
    if base:  # README: GitHub stops rendering READMEs over 512 KB, so link to the video page instead
        return f'<a href="{base}{tpage(r, lang)}#summary" {NT}>📖 {T["read"]}</a>'
    return f'<details><summary>{T["read"]}</summary>{paras(text)}</details>'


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
        L += [row_html(i, r, T, lang, SITE) for i, r in enumerate(items, 1)]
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
td:nth-child(6){min-width:200px;font-size:14px}
td:nth-child(7){min-width:120px;font-size:14px}
details summary{cursor:pointer;color:var(--accent);font-weight:600;white-space:nowrap}
details[open]{min-width:340px}
details p{margin:8px 0}
.player{position:relative;padding-top:56.25%;margin:16px 0 8px;border-radius:10px;overflow:hidden;background:#000}
.player iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.transcript p{margin:0 0 12px}
.transcript a.ts{font-variant-numeric:tabular-nums;font-size:13px;text-decoration:none;margin-right:6px}
.meta{color:var(--muted);font-size:14px}
footer{margin-top:40px;color:var(--muted);font-size:13px}
.tags{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.tag{font:inherit;font-size:12px;line-height:1.6;padding:0 8px;border-radius:999px;border:1px solid var(--line);
  background:var(--bg);color:var(--muted);cursor:pointer;text-decoration:none;white-space:nowrap}
.tag:hover{border-color:var(--accent);color:var(--fg)}
.tag.on{background:var(--accent);border-color:var(--accent);color:#fff}
.filters{position:sticky;top:0;z-index:5;background:var(--bg);padding:12px 0 10px;border-bottom:1px solid var(--line);margin:12px 0 8px}
.filters input[type=search]{width:100%;font:inherit;padding:9px 12px;border:1px solid var(--line);border-radius:8px;
  background:var(--card);color:var(--fg)}
.filters input[type=search]:focus{outline:2px solid var(--accent);outline-offset:-1px}
.fgroup{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin-top:8px}
.fgroup b{font-size:12px;color:var(--muted);font-weight:600;min-width:72px}
.fgroup .tag small{opacity:.7;margin-left:3px}
.fstatus{display:flex;gap:12px;align-items:center;margin-top:8px;font-size:13px;color:var(--muted)}
.fstatus button{font:inherit;font-size:13px;color:var(--accent);background:none;border:0;cursor:pointer;padding:0}
.fstatus button[hidden]{display:none}
.empty{color:var(--muted);font-style:italic}
tr[hidden],section[hidden],.empty[hidden]{display:none}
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
    out += [filter_bar(rows, T, lang)]
    for anchor, heading, items in (("long", T["long"], long_), ("short", T["short"], short)):
        out += [f'<section data-total="{len(items)}"><h2 id="{anchor}">{heading} <small class="count"></small></h2>',
                "<table>", "<tr>" + "".join(f"<th>{c}</th>" for c in T["cols"]) + "</tr>"]
        out += [row_html(i, r, T, lang, "") for i, r in enumerate(items, 1)]
        out += ["</table></section>"]
    out += [f'<p class="empty" hidden>{T["f_none"]}</p>', f"<script>{FILTER_JS}</script>"]
    out += [f'<footer><a href="{readme_url}" {NT}>GitHub</a></footer>', "</div>\n</body>\n</html>\n"]
    return "\n".join(out)


def filter_bar(rows, T, lang):
    from collections import Counter
    count = Counter(t for r in rows for t in r["tags"])
    years = sorted((t for t in count if t.isdigit()), reverse=True)
    groups = [("year", T["f_year"], years),
              ("format", T["f_format"], [t for t in tagmod.FORMATS if t in count]),
              ("topic", T["f_topic"], sorted((t for t in tagmod.TOPICS if t in count),
                                             key=lambda t: tagmod.label(t, lang)))]
    out = ['<div class="filters">',
           f'<input type="search" id="q" placeholder="{T["f_search"]}" aria-label="{T["f_search"]}">']
    for gid, name, tags_ in groups:
        out.append(f'<div class="fgroup" data-group="{gid}"><b>{name}</b>' + "".join(
            f'<button type="button" class="tag" data-tag="{t}">{html.escape(tagmod.label(t, lang))}'
            f'<small>{count[t]}</small></button>' for t in tags_) + "</div>")
    shown = T["f_shown"].replace("{n}", '<span id="n"></span>').replace("{t}", str(len(rows)))
    out.append(f'<div class="fstatus"><span>{shown}</span>'
               f'<button type="button" id="clear" hidden>✕ {T["f_clear"]}</button></div></div>')
    return "\n".join(out)


# Filter: text search (accent/case-insensitive, all words must match) + tags
# (OR inside a group, AND across groups). State is kept in the URL: ?q=...&tag=a&tag=b
FILTER_JS = r"""
(function(){
const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const rows=[...document.querySelectorAll('tr[data-tags]')];
rows.forEach(r=>{r._t=r.dataset.tags.split(' ');r._x=norm(r.textContent)});
const group={};document.querySelectorAll('.fgroup').forEach(g=>g.querySelectorAll('.tag').forEach(b=>group[b.dataset.tag]=g.dataset.group));
const q=document.getElementById('q'),sel=new Set();
const p=new URLSearchParams(location.search);q.value=p.get('q')||'';p.getAll('tag').forEach(t=>group[t]&&sel.add(t));
function apply(push){
  const words=norm(q.value).split(/\s+/).filter(Boolean),by={};
  sel.forEach(t=>(by[group[t]]=by[group[t]]||[]).push(t));
  let n=0;
  rows.forEach(r=>{const ok=words.every(w=>r._x.includes(w))&&Object.values(by).every(g=>g.some(t=>r._t.includes(t)));r.hidden=!ok;if(ok)n++});
  document.querySelectorAll('section[data-total]').forEach(s=>{const v=s.querySelectorAll('tr[data-tags]:not([hidden])').length;
    s.hidden=!v;s.querySelector('.count').textContent=(words.length||sel.size)?'('+v+')':''});
  document.querySelectorAll('.tag[data-tag]').forEach(b=>b.classList.toggle('on',sel.has(b.dataset.tag)));
  document.getElementById('n').textContent=n;
  document.querySelector('.empty').hidden=n>0;
  document.getElementById('clear').hidden=!(words.length||sel.size);
  if(push){const u=new URLSearchParams();if(q.value.trim())u.set('q',q.value.trim());sel.forEach(t=>u.append('tag',t));
    history.replaceState(null,'',(u.toString()?'?'+u:location.pathname)+location.hash)}
}
document.addEventListener('click',e=>{const b=e.target.closest('button.tag');if(!b)return;
  const t=b.dataset.tag;sel.has(t)?sel.delete(t):sel.add(t);apply(true);
  if(!b.closest('.filters'))document.querySelector('.filters').scrollIntoView({behavior:'smooth'})});
let timer;q.addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(()=>apply(true),120)});
document.getElementById('clear').addEventListener('click',()=>{q.value='';sel.clear();apply(true)});
apply(false);
})();
"""


def transcript_page(r, T, lang):
    vid, url = r["id"], f"https://www.youtube.com/watch?v={r['id']}"
    t = html.escape(r["title"])
    other = (f'🇧🇷 <b>Português</b> &nbsp;|&nbsp; 🇺🇸 <a href="{vid}.en.html">English</a>' if lang == "pt"
             else f'🇧🇷 <a href="{vid}.html">Português</a> &nbsp;|&nbsp; 🇺🇸 <b>English</b>')
    back = "../index.html" if lang == "pt" else "../en.html"

    def ts_link(m):
        h, mi, se = map(int, m.group(1).split(":"))
        sec = h * 3600 + mi * 60 + se
        label = m.group(1) if h else f"{mi}:{se:02d}"
        return f'<a class="ts" href="{url}&amp;t={sec}s" {NT}>{label}</a>'

    body = []
    for p in r["transcript"].split("\n\n"):
        if p.strip():
            body.append("<p>" + re.sub(r"^\[(\d+:\d\d:\d\d)\]", ts_link, html.escape(p.strip())) + "</p>")
    summ = r["summ"].get(lang, {})
    out = [f'<!DOCTYPE html>\n<html lang="{T["html_lang"]}">\n<head>\n<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f'<title>{T["t_title"]}: {t}</title>', f"<style>{CSS}</style>\n</head>\n<body>\n<div class=\"wrap\">",
           "<!-- Generated by scripts/build.py from data/. Do not edit by hand. -->",
           f'<div class="lang">{other}</div>', f'<p><a href="{back}">← {T["back"]}</a></p>',
           f"<h1>{t}</h1>",
           f'<p class="meta">{html.escape(r["channel"])} · {dur(r["duration_sec"])} · {T["date"](r["upload_date"])} · '
           f'<a href="{url}" {NT}>{T["watch"]}</a></p>',
           tag_chips(r, lang, back),
           f'<div class="player"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" title="{t}" '
           'allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy"></iframe></div>']
    if summ.get("summary"):
        out += [f'<h2 id="summary">{T["s_title"]}</h2>', f'<p><b>{html.escape(summ.get("brief", ""))}</b></p>',
                paras(summ["summary"]), f'<p class="note">{T["s_note"]}</p>']
    out += [f'<h2>{T["t_title"]}</h2>']
    out += ([f'<p class="note">{T["t_note"]}</p>', '<div class="transcript">'] + body + ["</div>"]
            if body else [f'<p class="note">{T["no_t"]}</p>'])
    out += [f'<footer><a href="{back}">← {T["back"]}</a></footer>', "</div>\n</body>\n</html>\n"]
    return "\n".join(out)


def main():
    rows, updated = load()
    tdir = os.path.join(ROOT, "docs", "t")
    os.makedirs(tdir, exist_ok=True)
    wanted = {tpage(r, lang)[2:] for r in rows for lang in TXT}
    for fn in os.listdir(tdir):  # drop pages of videos no longer in the archive
        if fn.endswith(".html") and fn not in wanted:
            os.remove(os.path.join(tdir, fn))
    for lang, T in TXT.items():
        for r in rows:
            with open(os.path.join(ROOT, "docs", tpage(r, lang)), "w", encoding="utf-8") as f:
                f.write(transcript_page(r, T, lang))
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
