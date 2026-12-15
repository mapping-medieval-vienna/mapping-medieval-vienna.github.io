"""Jahresangaben der zeitlichen Abschnitte aus den internen Formular-Dateien übernehmen.

Die TEI-Dateien der Website haben an den Abschnitten (div type="section-temporal") keine
Jahresangabe. Die internen Dateien haben sie als <note> (KB-E, KB-E2, GB-E); für GB-C und GB-D
gibt es keine <note>, dort wird das Jahr aus der Überschrift gelesen, wenn sie eines nennt
(„Anno xxxviiiº“).

Einmalig ausgeführt; das Ergebnis data/abschnitte.csv liegt im Repository:

    python3 build/abschnitte.py data/abschnitte.csv INTERN/*_formular.xml

Spalten: Band (Datei der Website), Nr (Abschnitt in Dokumentreihenfolge), Erster Eintrag, Jahr,
Quelle. Die Abschnitte der internen Dateien und der Website stimmen in Zahl und Reihenfolge überein;
der Build ordnet sie über die Nummer zu und prüft den ersten Eintrag. Die Jahresangabe gilt als
normativ; übernommen wird die Jahreszahl am Anfang der Notiz („1429 (Wirsing)
(nachgetragen)“ → 1429). Notizen ohne Jahreszahl am Anfang (in GB-D) zählen nicht.
"""
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from model import heading_year  # noqa: E402

TEI = "{http://www.tei-c.org/ns/1.0}"


# Reihenfolge der internen Dateien innerhalb einer Datei der Website
FILES = [("KB-E_", "KB-E"), ("KB-E2_", "KB-E2_GB-C"), ("GB-C_", "KB-E2_GB-C"),
         ("GB-D_A", "GB-D"), ("GB-D_K", "GB-D"), ("GB-E_1474", "GB-E"), ("GB-E_1497", "GB-E")]


def band(name):
    for i, (key, ed) in enumerate(FILES):
        if key in name and not (key == "KB-E_" and "KB-E2_" in name):
            return i, ed
    raise ValueError(name)


def one_year(text):
    """Die Jahreszahl am Anfang der Notiz; der Rest („(Wirsing) (nachgetragen)“,
    „(im Text steht 1424)“) fällt weg. Notizen ohne Jahreszahl am Anfang zählen nicht."""
    m = re.match(r"\s*(1[45]\d\d)\b", text or "")
    return m.group(1) if m else ""


def sections(path):
    ed = band(Path(path).name)[1]
    for d in ET.parse(path).iter(TEI + "div"):
        if d.get("type") != "section-temporal":
            continue
        note = d.find(TEI + "note")
        head = d.find(TEI + "head")
        first = next((e.get("n") for e in d.iter(TEI + "div") if e.get("type") == "entry"), "")
        year, source = (one_year("".join(note.itertext())), "note") if note is not None else ("", "")
        if not year:
            htext = " ".join("".join(head.itertext()).split()) if head is not None else ""
            year, source = heading_year(htext), "Überschrift"
        yield ed, first, (year if year else ""), (source if year else "")


def main(out, files):
    files = sorted(files, key=lambda f: band(Path(f).name)[0])
    rows, nr = [], {}
    for f in files:
        for ed, first, year, source in sections(f):
            nr[ed] = nr.get(ed, 0) + 1
            rows.append((ed, nr[ed], first, year, source))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Band", "Nr", "Erster Eintrag", "Jahr", "Quelle"])
        w.writerows(rows)
    print(len(rows), "Abschnitte,", sum(1 for r in rows if r[3]), "mit Jahr ->", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
