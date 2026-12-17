#!/usr/bin/env python3
"""Baut die statische Website nach _site/.

    python3 build/build.py --daten ../daten [--out _site]

--daten zeigt auf einen Checkout des Repositorys mapping-medieval-vienna/daten
(daraus kommen die Hausbiografien in haeuser/biografien/).

Erzeugt:
  /KB-E, /KB-E2_GB-C, /KB-E2, /GB-C, /GB-D, /GB-E      Bandübersichten mit Konkordanz
  /KB-E/013, /KB-E/013-3, …                             Seiten und Einträge (Viewer)
  /KB-E2/003, /KB-E/509, /KB-E2/003-1, /KB-E/509-1      Zweitadressen für KB-E2
  /projekt, /edition, /edition/seitenkonkordanz, …      Info-Seiten aus pages/*.md
  /haeuser, /haeuser/DB0001                             Hausbiografien
  /suche                                                Suche
  viewer.html, info.html, search.html                   Weiterleitungen alter Adressen
  sitemap.xml, data/haeuser.json
"""

import argparse
import csv
import html
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from markdown_it import MarkdownIt

sys.path.insert(0, str(Path(__file__).parent))
import model  # noqa: E402
from model import BOOK_TITLES, local, page_ref, page_aliases, entry_aliases, page_redirects, entry_redirects  # noqa: E402

SITE = "https://mapping-medieval-vienna.github.io"
ROOT = Path(__file__).resolve().parent.parent
STATIC = ["css", "js", "lib", "data", "anno-domini.jpg", "robots.txt", "index.html", "suche.html", "404.html"]

ARCHIVE = {
    "KB-E": ("2.1.2.1.B1.6a", "https://wais.wien.gv.at/document/f096ff02-f378-4b31-a988-d6aa50befb98", "1420–1437"),
    "KB-E2": ("2.1.2.1.B1.6b.1", "https://wais.wien.gv.at/document/521f2896-1c04-4440-8add-dbd8409d8053", "1420–1437"),
    "GB-C": ("2.1.2.1.B1.6b.2", "https://wais.wien.gv.at/document/9ae1035e-5cfe-45d5-b221-57b1cab90785", "1420–1437"),
    "GB-D": ("2.1.2.1.B1.7", "https://wais.wien.gv.at/document/4ca72b9f-7faa-40ef-87be-aa29c4fb2c99", "1438–1473"),
    "GB-E": ("2.1.2.1.B1.8", "https://wais.wien.gv.at/document/Stueck_7b98913f-a2cc-42d2-8794-8bff542e41bf", "1474–1517"),
}

# Info-Seiten: (alter p-Parameter, neue Adresse, Navigationstext, wip)
INFO = [
    ("Projekt", [("projekt/index", "projekt", "Über das Projekt", False)]),
    ("Edition", [
        ("edition/ueber-die-edition", "edition", "Über die Edition", False),
        ("edition/seitenkonkordanz", "edition/seitenkonkordanz", "Seitenkonkordanz", False),
        ("edition/zitieren", "edition/zitieren", "Zitieren", False),
    ]),
    ("Auswertung", [
        ("auswertung/ueber-die-auswertung", "auswertung", "Über die Auswertung", False),
        ("auswertung/formular-ansicht", "auswertung/formular-ansicht", "Formular-Ansicht", False),
        ("auswertung/preise", "auswertung/preise", "Preise", False),
        ("auswertung/haeuser", "auswertung/haeuser", "Häuser", True),
        ("auswertung/personen", "auswertung/personen", "Personen", True),
    ]),
    ("Workflows", [
        ("workflows/ueber-die-workflows", "workflows", "Über die Workflows", False),
        ("workflows/transkription", "workflows/transkription", "Transkription", False),
        ("workflows/transkriptionsrichtlinien", "workflows/transkriptionsrichtlinien", "Transkriptionsrichtlinien", False),
        ("workflows/formular-erstellung", "workflows/formular-erstellung", "Formular-Erstellung", False),
        ("workflows/extraktion-der-daten", "workflows/extraktion-der-daten", "Extraktion der Daten", False),
    ]),
    ("Hilfsmittel", [
        ("hilfsmittel/ueber-die-hilfsmittel", "hilfsmittel", "Über die Hilfsmittel", False),
        ("hilfsmittel/modell-fuer-transkribus", "hilfsmittel/modell-fuer-transkribus", "Modell für Transkribus", False),
        ("hilfsmittel/gazetteer", "hilfsmittel/gazetteer", "Gazetteer", True),
        ("hilfsmittel/heiligenkalender", "hilfsmittel/heiligenkalender", "Heiligenkalender", True),
        ("hilfsmittel/python-skripte", "hilfsmittel/python-skripte", "Python-Skripte", True),
    ]),
    ("Glossar", [
        ("glossar/ueber-das-glossar", "glossar", "Über das Glossar", False),
        ("glossar/berufe", "glossar/berufe", "Berufe", False),
    ]),
    ("Rechtliches", [
        ("datenschutz", "datenschutz", "Datenschutz", False),
        ("impressum", "impressum", "Impressum", False),
    ]),
]
INFO_MAP = {old: new for _, items in INFO for old, new, _, _ in items}
INFO_MAP.update({
    "suchmaschinen/liste-hausbiografien": "haeuser",
    "suchmaschinen/liste-KB-E": "KB-E",
    "suchmaschinen/liste-KB-E2_GB-C": "KB-E2_GB-C",
    "suchmaschinen/liste-GB-D": "GB-D",
    "suchmaschinen/liste-GB-E": "GB-E",
})
NAV_EXTRA = {  # zusätzliche Navigationspunkte (Daten), hinter den Info-Seiten der Rubrik
    "Edition": [("KB-E", "Kaufbuch E"), ("KB-E2_GB-C", "Kaufbuch E2 / Gewerbuch C"),
                ("GB-D", "Gewerbuch D"), ("GB-E", "Gewerbuch E")],
    "Auswertung": [("haeuser", "Liste der Hausbiografien")],
}

esc = html.escape


# ── Hilfen ────────────────────────────────────────────────────────────────

class Out:
    def __init__(self, root):
        self.root = Path(root)
        self.count = 0

    def write(self, path, text):
        """path ohne führenden Schrägstrich und ohne .html, z. B. 'KB-E/013-3'."""
        f = self.root / (path + ".html" if not path.endswith((".html", ".xml", ".json", ".txt")) else path)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        self.count += 1


def header(extra_title="", extra_href=""):
    if extra_href:
        t = f'<a id="edition-title" href="{extra_href}" title="Übersicht des Bandes">{esc(extra_title)}</a>'
    else:
        t = f'<span id="edition-title">{esc(extra_title)}</span>'
    return f"""<header id="site-header">
  <a id="site-title" href="/">Mapping Medieval Vienna</a>
  {t}
  <span id="header-sep"></span>
  <a href="/suche">Suche</a>
  <a href="/impressum">Impressum</a>
  <a href="/datenschutz">Datenschutz</a>
</header>"""


def head(title, canonical=None, description=None, css=("base",), robots=None):
    links = "\n".join(f'  <link rel="stylesheet" href="/css/{c}.css">' for c in css)
    meta = ""
    if description:
        meta += f'\n  <meta name="description" content="{esc(description)}">'
    if canonical:
        meta += f'\n  <link rel="canonical" href="{SITE}{canonical}">'
    if robots:
        meta += f'\n  <meta name="robots" content="{robots}">'
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>{meta}
{links}
</head>"""


def pad_page(book, p):
    return f"{int(p):0{model.PAD[book]}d}"


def viewer_url(query, fragment):
    """Alte viewer.html-Adresse -> neue Adresse (gleiche Logik wie js/redirect.js)."""
    q = {k: v[0] for k, v in parse_qs(query).items()}
    suffix = "?ansicht=formular" if q.get("ansicht") == "formular" else ""
    m = re.match(r"^(KB-E2|KB-E|GB-[CDE])-(\d+)-(\d+)$", q.get("entry", ""))
    if m:
        book, p, i = m.groups()
        if book == "KB-E" and int(p) > 508:
            book = "KB-E2"
        return f"/{book}/{pad_page(book, p)}-{i}{suffix}"
    ed = q.get("e")
    if ed in model.EDITIONS:
        n = re.match(r"\d+", unquote(fragment or ""))
        if n:
            book, label = page_ref(ed, n.group())
            return f"/{book}/{label}{suffix}"
        return f"/{ed}"
    return "/"


def rewrite_url(u, bios=None):
    """Alte Website-Adressen in Markdown-Texten auf das neue Schema umschreiben."""
    if u.startswith(SITE + "/"):
        u = u[len(SITE):]
    if u.startswith("/"):
        u = u[1:]
    if not re.match(r"^(info|viewer|search|index)\.html", u):
        return None
    parts = urlsplit(u)
    q = parse_qs(parts.query)
    frag = ("#" + parts.fragment) if parts.fragment else ""
    if parts.path == "index.html":
        return "/" + frag
    if parts.path == "search.html":
        return "/suche" + ("?" + parts.query if parts.query else "")
    if parts.path == "viewer.html":
        return viewer_url(parts.query, parts.fragment)
    p = q.get("p", ["projekt/index"])[0]
    m = re.match(r"^daten/haeuser/biografien/(DB\d+)[a-z]*$", p)
    if m:
        if (bios is not None and m.group(1) not in bios) or not re.fullmatch(r"DB\d{4}", m.group(1)):
            return ""          # kein Ziel: Link entfernen
        return f"/haeuser/{m.group(1)}"
    if p in INFO_MAP:
        return "/" + INFO_MAP[p] + frag
    return "/" + p + frag


def rewrite_links(htmltext, bios=None):
    def repl(m):
        new = rewrite_url(html.unescape(m.group(2)), bios)
        if new is None:
            return m.group(0)
        if new == "":
            return m.group(1) + 'data-no-target=""'
        return f'{m.group(1)}href="{esc(new)}"'
    out = re.sub(r'(<a\s[^>]*?)href="([^"]*)"', repl, htmltext)
    # Links ohne Ziel: <a data-no-target>X</a> -> X
    return re.sub(r'<a\s[^>]*data-no-target=""[^>]*>(.*?)</a>', r"\1", out, flags=re.S)


# ── TEI -> statisches HTML (nur für Suchmaschinen und ohne JavaScript) ──────

def tei_html(node):
    """Lesetext für Suchmaschinen und Browser ohne JavaScript; der Viewer ersetzt ihn
    beim Laden durch die volle Darstellung aus der TEI-Datei (normal und Formular)."""
    t = local(node)
    inner = esc(node.text or "")
    for c in node:
        inner += tei_html(c) + esc(c.tail or "")
    if t == "lb":
        return "<br>"
    if t == "pb":
        return ""
    if t == "del":
        return f"<del>{inner}</del>"
    if t == "add":
        return f"<ins>{inner}</ins>"
    if t in ("p", "fw", "head"):
        return f'<div class="tei-{t}">{inner}</div>'
    return inner


def static_entry(e, parts, cont=False):
    label = e.eid + (" (Forts.)" if cont else "")
    body = "".join(tei_html(p) for p in parts)
    return (f'<div class="entry"><div class="entry-head"><a href="{e.path}">{esc(e.book)} {esc(label)}</a></div>'
            f"{body}</div>")


def static_page(p):
    out = [f'<div class="tei-head">{esc(h)}</div>' for h in p.headings]
    out += [static_entry(e, parts, True) for e, parts in p.continuations]
    out += [static_entry(e, parts) for e, parts in p.entries]
    if not p.entries and not p.continuations:
        out.append("<p>Keine Einträge auf dieser Seite.</p>")
    return "\n".join(out)


def entry_parts(e):
    return [c for c in e.node if local(c) in ("p", "fw")]


# ── Viewer-Seiten ───────────────────────────────────────────────────────────

def viewer_html(p, book_pages, mmv, title, description, canonical, static, ed_title):
    i = book_pages.index(p)
    prev_p = book_pages[i - 1] if i > 0 else None
    next_p = book_pages[i + 1] if i + 1 < len(book_pages) else None
    nav = [f'<a class="page-link" href="/{p.book}">Übersicht {esc(p.book)}</a>']
    if prev_p:
        nav.append(f'<a class="page-link" href="{prev_p.path}">← {esc(prev_p.label)}</a>')
    if next_p:
        nav.append(f'<a class="page-link" href="{next_p.path}">{esc(next_p.label)} →</a>')
    return f"""{head(title, canonical, description, css=("base", "viewer"))}
<body>

{header(ed_title, "/" + p.book)}

<div id="layout">

  <nav id="page-nav"><h3>Seiten</h3>
    {"".join(nav)}
  </nav>

  <div id="content">

    <div id="transcript-pane">
      <div id="pane-controls">
        <button class="nav-btn" id="btn-prev" title="Vorherige Seite">&#8592;</button>
        <button class="nav-btn" id="btn-next" title="Nächste Seite">&#8594;</button>
        <a id="page-cite" class="cite-link" href="{esc(p.path)}" title="Zitierlink dieser Seite kopieren"><span class="page-cite-label">{esc(p.book)} {esc(p.label)}</span> <span class="cite-icon" aria-hidden="true">&#10697;</span></a>
        <div class="view-toggle">
          <span class="view-toggle-label" id="toggle-label-line">zeilengetreu</span>
          <button class="view-toggle-switch" id="toggle-form" role="switch" aria-checked="false" title="Ansicht wechseln">
            <span class="view-toggle-thumb"></span>
          </button>
          <span class="view-toggle-label" id="toggle-label-form">Formularansicht</span>
        </div>
      </div>
      <div id="static-transcript">
{static}
      </div>
    </div>

    <div id="facsimile-pane">
      <h3 id="facs-label">Faksimile</h3>
      <div id="openseadragon"></div>
    </div>

  </div>
</div>

<script>window.MMV = {json.dumps(mmv, ensure_ascii=False)};</script>
<script src="/lib/openseadragon.min.js"></script>
<script src="/js/viewer.js"></script>
<script src="/js/cite.js"></script>
</body>
</html>
"""


def years(entries):
    ys = sorted(e.year for e in entries if e.year)
    if not ys:
        return ""
    return ys[0] if ys[0] == ys[-1] else f"{ys[0]}–{ys[-1]}"


def build_viewer(out, eds, books, sitemap):
    for ed in eds.values():
        for p in ed.pages:
            bp = books[p.book]
            ents = [e for e, _ in p.entries]
            yr = years(ents)
            t_book = BOOK_TITLES[p.book]
            desc = f"{t_book}, Seite {p.label}"
            if ents:
                desc += f": Einträge {p.book} {ents[0].eid}" + (f" bis {ents[-1].eid}" if len(ents) > 1 else "")
            if yr:
                desc += f" ({yr})"
            desc += ". Transkription und Faksimile."
            mmv = {"edition": ed.key, "n": p.n}
            title = f"{p.book} {p.label} – {t_book} – Mapping Medieval Vienna"
            page_html = viewer_html(p, bp, mmv, title, desc, p.path, static_page(p), t_book)
            out.write(p.path[1:], page_html)
            sitemap.append(p.path)
            for b, label in page_aliases(ed.key, p.n):
                out.write(f"{b}/{label}", page_html)
            for b, label in page_redirects(ed.key, p.n):
                out.write(f"{b}/{label}", redirect_html(p.path, f"{p.book} {p.label}"))
            for e, parts in p.entries:
                eparts = entry_parts(e)
                mmv_e = {"edition": ed.key, "n": p.n, "entry": e.eid}
                t = f"{e.book} {e.eid} – {t_book} – Mapping Medieval Vienna"
                d = f"{t_book}, Eintrag {e.eid}"
                if e.year:
                    d += f" ({e.year})"
                if e.first_line:
                    d += f": {e.first_line[:120]}"
                static = static_entry(e, eparts) + f'\n<p><a href="{p.path}">ganze Seite {p.label}</a></p>'
                eh = viewer_html(p, bp, mmv_e, t, d, e.path, static, t_book)
                out.write(e.path[1:], eh)
                sitemap.append(e.path)
                for b, alias in entry_aliases(e.book, e.eid):
                    out.write(f"{b}/{alias}", eh)
                for b, alias in entry_redirects(e.book, e.eid):
                    out.write(f"{b}/{alias}", redirect_html(e.path, f"{e.book} {e.eid}"))


def redirect_html(target, label):
    """Weiterleitung einer alten Adresse; Abfrage (?ansicht=formular) und Anker bleiben erhalten."""
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<title>{esc(label)} – Mapping Medieval Vienna</title>
<link rel="canonical" href="{SITE}{target}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}" + location.search + location.hash);</script>
</head>
<body>
<p>Diese Seite hat jetzt die Adresse <a href="{target}">{SITE}{target}</a>.</p>
</body>
</html>
"""


# ── Info-Layout (Info-Seiten, Bandübersichten, Häuser) ──────────────────────

def info_nav(current):
    out = []
    for section, items in INFO:
        out.append(f'<div class="info-nav-section">{esc(section)}</div>')
        for _, new, label, wip in items:
            cls = "info-nav-link" + (" active" if new == current else "")
            badge = '<span class="wip-badge">in Vorbereitung</span>' if wip else ""
            out.append(f'<a class="{cls}" href="/{new}">{esc(label)}{badge}</a>')
        for new, label in NAV_EXTRA.get(section, []):
            cls = "info-nav-link" + (" active" if new == current else "")
            out.append(f'<a class="{cls}" href="/{new}">{esc(label)}</a>')
    return "\n".join(out)


def info_page(path, title, body, description=None, robots=None):
    return f"""{head(title + " – Mapping Medieval Vienna", "/" + path, description, css=("base", "info"), robots=robots)}
<body>

{header()}

<div id="info-layout">
  <nav id="info-nav">
    <div id="info-nav-inner">
{info_nav(path)}
    </div>
  </nav>
  <main id="info-main">
    <article id="info-content">
{body}
    </article>
  </main>
</div>
<script src="/js/cite.js"></script>
</body>
</html>
"""


def slugify(value, separator="-"):
    v = value.lower()
    v = re.sub(r"[äöüß]", lambda m: {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}[m.group()], v)
    v = re.sub(r"[^a-z0-9]+", separator, v)
    return v.strip(separator)


MD = MarkdownIt("commonmark", {"html": True}).enable("table").enable("strikethrough")


def render_md(md_text):
    """Markdown wie GitHub/marked: Listen dürfen ohne Leerzeile auf einen Absatz folgen."""
    out = MD.render(md_text)
    seen = {}

    def add_id(m):
        text = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
        slug = slugify(text) or "abschnitt"
        if slug in seen:
            seen[slug] += 1
            slug = f"{slug}-{seen[slug]}"
        else:
            seen[slug] = 0
        return f'<h{m.group(1)} id="{slug}">{m.group(2)}</h{m.group(1)}>'
    return re.sub(r"<h([1-6])>(.*?)</h\1>", add_id, out, flags=re.S)


def decorate(htmltext):
    # Rück-Link vor der H1 neben die Überschrift setzen
    htmltext = re.sub(
        r'^(\s*<p><a name="[^"]*"></a></p>)?\s*<p><a (href[^>]*)>([^<]*)</a></p>\s*(<h1[^>]*>.*?</h1>)',
        lambda m: (m.group(1) or "") + f'<div class="page-title-row">{m.group(4)}<a {m.group(2)}>{m.group(3)}</a></div>',
        htmltext, count=1, flags=re.S)
    # [Edition](…) vor ### neben die Überschrift setzen (Biografien)
    return re.sub(
        r'<p><a href="([^"]*)">Edition</a></p>\s*(<h3[^>]*>.*?</h3>)',
        r'<div class="entry-heading">\2<a class="entry-edition-link" href="\1">Edition</a></div>', htmltext, flags=re.S)


def build_info(out, sitemap):
    for _, items in INFO:
        for old, new, label, wip in items:
            src = ROOT / "pages" / f"{old}.md"
            md = src.read_text(encoding="utf-8") if src.exists() else f"# {label}\n"
            lines = [l for l in md.strip().splitlines() if l.strip()]
            if len(lines) <= 1:
                title = re.sub(r"^#+\s*", "", lines[0]) if lines else label
                body = f'<h1>{esc(title)}</h1>\n<p class="wip-notice">Diese Seite ist in Vorbereitung.</p>'
                robots = "noindex"
            else:
                body = decorate(rewrite_links(render_md(md)))
                robots = None
                sitemap.append("/" + new)
            out.write(new, info_page(new, label, body, robots=robots))


# ── Bandübersichten mit Konkordanz ─────────────────────────────────────────

def load_konkordanz(edition):
    f = ROOT / "data" / "konkordanz" / f"{edition}.csv"
    rows = list(csv.reader(f.open(encoding="utf-8-sig")))
    hdr = [" ".join(h.split()) for h in rows[0]]
    out = {}
    for r in rows[1:]:
        d = dict(zip(hdr, r))
        m = re.search(r"_(\d+)$", d.get("Scan-Dateiname", ""))
        if m:
            out[int(m.group(1))] = d
    return out


# Seiten, auf denen die Edition nicht beginnen soll: der moderne Deckel von KB-E2 / GB-C (Scan 1, 2),
# der in der Edition vor GB-C 081 steht.
NOT_START = {("GB-C", "001"), ("GB-C", "002")}


def load_section_years(eds):
    """Jahresangaben der zeitlichen Abschnitte aus data/abschnitte.csv (siehe build/abschnitte.py),
    zugeordnet über die Reihenfolge; der erste Eintrag jedes Abschnitts muss übereinstimmen."""
    f = ROOT / "data" / "abschnitte.csv"
    rows = {}
    with open(f, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.setdefault(r["Band"], []).append(r)
    for key, ed in eds.items():
        secs = [s for p in ed.pages for s in p.sections]
        rs = rows.get(key, [])
        firsts = [s.entries[0].eid if s.entries else "" for s in secs]
        if len(rs) != len(secs) or any(a != r["Erster Eintrag"] for a, r in zip(firsts, rs)):
            print(f"WARNUNG: {f.name} passt nicht zu {key}.xml, Jahre bleiben leer", file=sys.stderr)
            continue
        for s, r in zip(secs, rs):
            s.year = r["Jahr"]


def start_page(pages):
    """Erste Seite mit Text (Überschrift oder Eintrag); dorthin führen Startseite und Bandübersicht."""
    return next((p for p in pages if (p.entries or p.headings) and (p.book, p.label) not in NOT_START), pages[0])


def overview(out, key, title, pages, parts_note, sitemap):
    konk = {}
    for ed in {p.edition for p in pages}:
        konk[ed] = load_konkordanz(ed)
    n_entries = sum(len(p.entries) for p in pages)
    book_keys = []
    for p in pages:
        if p.book not in book_keys:
            book_keys.append(p.book)
    meta = []
    for b in book_keys:
        sig, url, yrs = ARCHIVE[b]
        meta.append(f'<li>{esc(BOOK_TITLES[b])} ({esc(b)}), {yrs}: WStLA Einzelstück <a href="{url}">{sig}</a></li>')
    if len(book_keys) == 1:
        opener = f'<a href="{start_page(pages).path}">Edition öffnen</a>'
    else:
        opener = "Edition öffnen: " + " · ".join(
            f'<a href="{start_page([p for p in pages if p.book == b]).path}">{esc(BOOK_TITLES[b])}</a>'
            for b in book_keys)
    rows = []
    last_book = None
    for p in pages:
        if len(book_keys) > 1 and p.book != last_book:
            rows.append(f'<tr class="konk-book"><th colspan="6">{esc(BOOK_TITLES[p.book])} ({esc(p.book)})</th></tr>')
            last_book = p.book
        k = konk[p.edition].get(p.n, {})
        fol = " / ".join(x for x in (k.get("Foliierung ar.", ""), k.get("Foliierung lat.", "")) if x.strip())
        ent = str(len(p.entries)) if p.entries else ""
        years = []
        for sec in p.sections:
            if sec.year and sec.year not in years:
                years.append(sec.year)
        rows.append(f'<tr><td><a href="{p.path}">{esc(p.book)} {esc(p.label)}</a></td>'
                    f'<td>{esc(k.get("Zählung Helmchen", ""))}</td><td>{esc(fol)}</td>'
                    f'<td class="num">{ent}</td><td>{esc(", ".join(p.letters))}</td><td>{esc(", ".join(years))}</td></tr>')
    csvs = " · ".join(f'<a href="/data/konkordanz/{ed}.csv">{ed}.csv</a>' for ed in sorted(konk))
    body = f"""<h1>{esc(title)}</h1>
<p class="cite-line">Zitierlink: <a class="cite-link" href="/{key}" title="Zitierlink kopieren">{SITE}/{key}</a> <span class="cite-icon" aria-hidden="true">&#10697;</span></p>
<ul>
{"".join(meta)}
</ul>
<p>{len(pages)} Seiten, {n_entries} Einträge. {opener}</p>
{parts_note}
<h2 id="konkordanz">Seiten und Konkordanz</h2>
<p>Die Tabelle ist eine gekürzte und ergänzte Fassung der <a href="/edition/seitenkonkordanz">Seitenkonkordanz</a>:
ohne Scan-Nummern und Kommentare, die arabische und lateinische Foliierung in einer Spalte;
ergänzt um die Zahl der Einträge sowie um die Buchstaben- und Jahresabschnitte, die auf der Seite beginnen.
Jahr ist das Jahr, mit dem ein zeitlicher Abschnitt beginnt, nach den Jahresangaben der Bearbeitung
(bei GB-C und GB-D aus der Überschrift gelesen). Einträge eines Abschnitts können auch aus späteren Jahren stammen.
Die vollständige Konkordanz: {csvs}.</p>
<table class="konkordanz">
<thead><tr><th>Seite</th><th>Zählung Helmchen</th><th>Foliierung</th><th>Einträge</th><th>Buchstabe</th><th>Jahr</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>"""
    out.write(key, info_page(key, title, body, description=f"{title}: Übersicht, Seiten und Konkordanz der digitalen Edition"))
    sitemap.append("/" + key)


def build_index(out_dir, books):
    """Die Karten der Startseite führen wie die Bandübersichten zur ersten Seite mit Text."""
    f = out_dir / "index.html"
    t = f.read_text(encoding="utf-8")
    for b, pages in books.items():
        t, n = re.subn(rf'(class="edition-card" href=")/{re.escape(b)}/[0-9]+(")',
                       rf"\g<1>{start_page(pages).path}\g<2>", t)
        assert n == 1, b
    f.write_text(t, encoding="utf-8")


def build_overviews(out, eds, books, sitemap):
    overview(out, "KB-E", "Kaufbuch E", books["KB-E"], "", sitemap)
    note = ("<p>Der zweite Teil von Kaufbuch E (Kaufbuch E2) ist mit Gewerbuch C zusammengebunden; "
            "die Edition folgt dem gebundenen Band. Die Seiten von KB-E2 setzen die Zählung von KB-E fort "
            "(509–586, im gebundenen Band Scan 003–080) und können auch als Teil von Kaufbuch E aufgerufen werden, "
            "zum Beispiel <a href=\"/KB-E2/527-1\">/KB-E2/527-1</a> oder <a href=\"/KB-E/527-1\">/KB-E/527-1</a>.</p>")
    overview(out, "KB-E2_GB-C", "Kaufbuch E2 / Gewerbuch C", eds["KB-E2_GB-C"].pages, note, sitemap)
    overview(out, "KB-E2", "Kaufbuch E2", books["KB-E2"],
             note + '<p>Gesamter Band: <a href="/KB-E2_GB-C">Kaufbuch E2 / Gewerbuch C</a>.</p>', sitemap)
    overview(out, "GB-C", "Gewerbuch C", books["GB-C"],
             '<p>Gewerbuch C ist mit Kaufbuch E2 zusammengebunden, siehe den gesamten Band '
             '<a href="/KB-E2_GB-C">Kaufbuch E2 / Gewerbuch C</a>.</p>', sitemap)
    overview(out, "GB-D", "Gewerbuch D", books["GB-D"], "", sitemap)
    overview(out, "GB-E", "Gewerbuch E", books["GB-E"], "", sitemap)


# ── Hausbiografien ──────────────────────────────────────────────────────────

def house_description(md):
    """Objekt und Lage: der erste Absatz nach „## Hausbiographie“, Zeilen mit „; “ verbunden.
    Beginnt die Biografie gleich mit den Besitzern (Zeilen mit Eintragslinks), gibt es keine Angabe."""
    m = re.search(r"^## Hausbiographie[ \t]*\n+((?:[^\n]+\n?)+)", md, flags=re.M)
    if not m:
        return ""
    lines = [l.strip() for l in m.group(1).splitlines()]
    if any("<a " in l for l in lines):
        return ""
    lines = [l.replace("**", "") for l in lines if l and not l.startswith("#")]
    desc = "; ".join(lines).replace(":; ", ": ")
    return desc if len(desc) <= 160 else desc[:159].rstrip() + "…"


def build_houses(out, daten, sitemap):
    src = Path(daten) / "haeuser" / "biografien"
    files = sorted(src.glob("DB*.md"))
    bios = {f.stem for f in files}
    rows = []
    for f in files:
        md = f.read_text(encoding="utf-8")
        md = md.replace("info.html?p=auswertung/haeuser", "/haeuser")
        desc = house_description(md)
        body = decorate(rewrite_links(render_md(md), bios))
        title = f.stem + (f" – {desc}" if desc else "") + " – Hausbiografie"
        out.write(f"haeuser/{f.stem}", info_page(f"haeuser/{f.stem}", title, body,
                                                 description=f"Hausbiografie {f.stem}: {desc}"))
        sitemap.append(f"/haeuser/{f.stem}")
        rows.append(f'<tr><td><a href="/haeuser/{f.stem}">{f.stem}</a></td><td>{esc(desc)}</td></tr>')
    body = f"""<h1>Liste der Hausbiografien</h1>
<p>{len(files)} Hausbiografien. Wie die Biografien entstehen, steht unter <a href="/auswertung/haeuser">Häuser</a>.
Die Hausbiografien und Haus-IDs sind noch in Bearbeitung; ihre Adressen können sich noch ändern.</p>
<table class="haeuser">
<thead><tr><th>ID</th><th>Objekt und Lage</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>"""
    out.write("haeuser", info_page("haeuser", "Liste der Hausbiografien", body,
                                   description="Liste aller veröffentlichten Hausbiografien"))
    sitemap.append("/haeuser")
    (out.root / "data" / "haeuser.json").write_text(json.dumps(sorted(bios)), encoding="utf-8")


# ── Weiterleitungen alter Adressen ──────────────────────────────────────────

def redirect_page(title):
    return f"""{head(title, robots="noindex")}
<body>
<p id="redirect-msg" style="font-family:system-ui,sans-serif;padding:2rem;">Weiterleitung … Falls nichts passiert: <a href="/">zur Startseite</a>.</p>
<script>window.MMV_INFO = {json.dumps(INFO_MAP)};</script>
<script src="/js/redirect.js"></script>
</body>
</html>
"""


def build_redirects(out):
    for name in ("viewer.html", "info.html", "search.html"):
        out.write(name, redirect_page("Mapping Medieval Vienna"))


def build_sitemap(out, paths):
    urls = "\n".join(f"  <url><loc>{SITE}{p if p != '/' else '/'}</loc></url>" for p in paths)
    out.write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n'
                             f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')


# ── Hauptprogramm ───────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daten", required=True, help="Checkout von mapping-medieval-vienna/daten")
    ap.add_argument("--out", default=str(ROOT / "_site"))
    a = ap.parse_args()
    out_dir = Path(a.out)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    for s in STATIC:
        src = ROOT / s
        if src.is_dir():
            shutil.copytree(src, out_dir / s)
        else:
            shutil.copy2(src, out_dir / s)
    out = Out(out_dir)
    eds = model.load_all(ROOT / "data")
    load_section_years(eds)
    books = model.books(eds)
    sitemap = ["/", "/suche"]
    build_info(out, sitemap)
    build_overviews(out, eds, books, sitemap)
    build_index(out_dir, books)
    build_houses(out, a.daten, sitemap)
    build_viewer(out, eds, books, sitemap)
    build_redirects(out)
    build_sitemap(out, sitemap)
    print(f"{out.count} Dateien erzeugt, {len(sitemap)} Adressen in der Sitemap -> {out_dir}")


if __name__ == "__main__":
    main()
