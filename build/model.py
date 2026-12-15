"""Seiten- und Eintragsmodell der Edition, gelesen aus den TEI-Dateien in data/.

Ein "Band" (edition) ist eine TEI-Datei: KB-E, KB-E2_GB-C, GB-D, GB-E.
Ein "Buch" (book) ist das Kürzel, unter dem zitiert wird: KB-E, KB-E2, GB-C, GB-D, GB-E.
KB-E2 und GB-C liegen zusammen im Band KB-E2_GB-C.

Seitenzählung im Band KB-E2_GB-C (pb/@n = Scan-Nummer des gebundenen Bandes):
  Scan 3–80   -> KB-E2, kanonisch mit der Zählung von KB-E fortgesetzt (Scan + 506 = 509–586)
  Scan 1, 2   -> Vorderdeckel, zwischen 80 und 81 eingefügt, zählen zu GB-C
  Scan 81–337 -> GB-C
"""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

T = "{http://www.tei-c.org/ns/1.0}"
EDITIONS = ["KB-E", "KB-E2_GB-C", "GB-D", "GB-E"]
KB_E2_OFFSET = 506

BOOK_TITLES = {
    "KB-E": "Kaufbuch E",
    "KB-E2": "Kaufbuch E2",
    "GB-C": "Gewerbuch C",
    "KB-E2_GB-C": "Kaufbuch E2 / Gewerbuch C",
    "GB-D": "Gewerbuch D",
    "GB-E": "Gewerbuch E",
}
PAD = {"KB-E": 3, "KB-E2": 3, "GB-C": 3, "GB-D": 4, "GB-E": 4}


def local(el):
    return el.tag.split("}")[-1] if isinstance(el.tag, str) else None


def page_ref(edition, n):
    """(Buch, Seitenlabel) der kanonischen Adresse für pb/@n eines Bandes."""
    n = int(n)
    if edition == "KB-E2_GB-C":
        if 3 <= n <= 80:
            return "KB-E2", f"{n + KB_E2_OFFSET:03d}"
        return "GB-C", f"{n:03d}"
    return edition, f"{n:0{PAD[edition]}d}"


def page_aliases(edition, n):
    """Weitere Adressen derselben Seite (nur KB-E2)."""
    n = int(n)
    if edition == "KB-E2_GB-C" and 3 <= n <= 80:
        return [("KB-E2", f"{n:03d}"), ("KB-E", f"{n + KB_E2_OFFSET:03d}")]
    return []


def entry_aliases(book, eid):
    if book != "KB-E2":
        return []
    p, i = eid.split("-")
    return [("KB-E2", f"{int(p) - KB_E2_OFFSET:03d}-{i}"), ("KB-E", eid)]


@dataclass
class Entry:
    eid: str                    # n-Attribut, z. B. "013-3", "509-1", "0449-3"
    book: str
    node: ET.Element
    start_page: "Page" = None
    year: str = ""
    first_line: str = ""

    @property
    def path(self):
        return f"/{self.book}/{self.eid}"


ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}


def roman(s):
    v = 0
    for a, b in zip(s, s[1:] + " "):
        x = ROMAN[a]
        v += -x if ROMAN.get(b, 0) > x else x
    return v


def heading_year(text):
    """Jahr aus einer Abschnittsüberschrift wie „Anno domini Mº ccccº xxº“ oder „Anno etc. xxxviᵗº“
    (nur für Abschnitte ohne datierte Einträge)."""
    t = text.lower()
    m = re.search(r"anno\b(.*)", t)
    if not m:
        return ""
    rest = m.group(1)
    m = re.search(r"\b(1[45]\d\d)\b", rest) or re.search(r"\b(\d\d)\b", rest)
    if m:
        return m.group(1) if len(m.group(1)) == 4 else "14" + m.group(1)
    for tok in re.findall(r"\b([ivxlc]+)[ᵗᵐ]?[º°]", rest):
        if tok.startswith("cccc") or tok in ("m",):
            continue
        v = roman(tok)
        if 0 < v < 100:
            return str(1400 + v)
    return ""


@dataclass
class Section:
    """Zeitlicher Abschnitt (div type="section-temporal"). Die TEI-Dateien der Website tragen
    am Abschnitt kein Jahr; es wird aus den Daten der Einträge bestimmt."""
    page: "Page"
    entries: list = field(default_factory=list)

    note: str = ""
    heading: str = ""

    @property
    def year(self):
        """Jahresangabe des Abschnitts (<note>), sonst das häufigste Jahr der Einträge. Das passt
        zum internen Datenstand in rund 95 % der Abschnitte; Abschnitte ohne Einträge bleiben leer."""
        if self.note:
            return self.note
        ys = [e.year for e in self.entries if e.year]
        if not ys:
            return heading_year(self.heading)
        return max(sorted(set(ys)), key=ys.count)


@dataclass
class Page:
    edition: str
    n: int                      # pb/@n
    facs: str
    book: str
    label: str
    index: int                  # Position im Band
    entries: list = field(default_factory=list)        # (Entry, [Teile]) die hier beginnen
    continuations: list = field(default_factory=list)  # (Entry, [Teile]) von früher begonnenen
    headings: list = field(default_factory=list)       # Abschnittsüberschriften (Text), die hier stehen
    letters: list = field(default_factory=list)        # Buchstabenabschnitte, die hier beginnen
    sections: list = field(default_factory=list)       # zeitliche Abschnitte, die hier beginnen

    @property
    def path(self):
        return f"/{self.book}/{self.label}"


@dataclass
class Edition:
    key: str
    pages: list
    entries: dict               # eid -> Entry


def formular_text(entry_node):
    for c in entry_node:
        if local(c) == "ab" and c.get("type") == "formular":
            return "".join(c.itertext())
    return ""


def heading_text(head):
    return " ".join("".join(head.itertext()).split())


def load_edition(data_dir, key):
    root = ET.parse(Path(data_dir) / f"{key}.xml").getroot()
    body = root.find(f".//{T}body")
    pages, entries = [], {}
    state = {"page": None, "section": None}

    def new_page(pb):
        n = int(pb.get("n"))
        book, label = page_ref(key, n)
        p = Page(key, n, pb.get("facs"), book, label, len(pages))
        pages.append(p)
        state["page"] = p

    def walk_entry(node):
        start = state["page"]
        eid = node.get("n")
        e = Entry(eid, start.book, node, start)
        ft = formular_text(node)
        for line in ft.splitlines():
            if "Ⓓ" in line:
                m = re.match(r"\s*(1[45]\d\d)", line)
                if m:
                    e.year = m.group(1)
                break
        first = next((l.strip() for l in ft.splitlines() if l.strip()), "")
        e.first_line = re.sub(r"^.*?[Ⓐ-ⓩ]", "", first).strip()
        entries[eid] = e
        if state["section"] is not None:
            state["section"].entries.append(e)
        pending = []
        for c in node:
            t = local(c)
            if t == "pb":
                if pending:
                    (start.entries if state["page"] is start else state["page"].continuations).append((e, pending))
                    pending = []
                new_page(c)
            elif t in ("p", "note", "fw"):
                if t == "note" and c.get("type") == "kommentar":
                    continue
                pending.append(c)
        if pending:
            (start.entries if state["page"] is start else state["page"].continuations).append((e, pending))
        elif not any(x[0] is e for x in start.entries):
            start.entries.append((e, []))

    def walk(node):
        t = local(node)
        if t == "pb":
            new_page(node)
            return
        if t == "div" and node.get("type") == "entry":
            if state["page"] is not None:
                walk_entry(node)
            return
        if t == "div" and state["page"] is not None:
            h = next((c for c in node if local(c) == "head"), None)
            if node.get("type") == "section-alphabetical" and h is not None:
                words = heading_text(h).split()
                if words:
                    state["page"].letters.append(words[0])
            elif node.get("type") == "section-temporal":
                n = next((c for c in node if local(c) == "note"), None)
                sec = Section(state["page"], note=" ".join("".join(n.itertext()).split()) if n is not None else "",
                              heading=heading_text(h) if h is not None else "")
                state["page"].sections.append(sec)
                state["section"] = sec
        if t == "head" and state["page"] is not None and node.get("type", "").startswith("heading"):
            state["page"].headings.append(heading_text(node))
        for c in node:
            walk(c)

    walk(body)
    return Edition(key, pages, entries)


def load_all(data_dir):
    return {k: load_edition(data_dir, k) for k in EDITIONS}


def books(editions):
    """Buch -> Liste der Seiten (in Bandreihenfolge)."""
    out = {}
    for ed in editions.values():
        for p in ed.pages:
            out.setdefault(p.book, []).append(p)
    return out


if __name__ == "__main__":
    import sys
    eds = load_all(sys.argv[1] if len(sys.argv) > 1 else "data")
    for k, ed in eds.items():
        print(k, len(ed.pages), "Seiten", len(ed.entries), "Einträge")
    for b, ps in books(eds).items():
        print(b, ps[0].label, "…", ps[-1].label, len(ps))
