# Mapping Medieval Vienna

Digitale Edition von vier mittelalterlichen Wiener Grundbüchern des frühen 15. Jahrhunderts,
gehostet als statische Website auf GitHub Pages.

**Live:** https://mapping-medieval-vienna.github.io/

## Die Bände

| Kürzel | Titel | Zeitraum | TEI-Datei |
|--------|-------|----------|-----------|
| `KB-E` | Kaufbuch E | 1420–1437 | `KB-E.xml` |
| `KB-E2` | Kaufbuch E2 | 1420–1437 | `KB-E2_GB-C.xml` |
| `GB-C` | Gewerbuch C | 1420–1437 | `KB-E2_GB-C.xml` |
| `GB-D` | Gewerbuch D | 1438–1473 | `GB-D.xml` |
| `GB-E` | Gewerbuch E | 1474–1517 | `GB-E.xml` |

Kaufbuch E2 und Gewerbuch C sind zusammengebunden und liegen in einer gemeinsamen TEI-Datei.

## Adressen

Seiten und Einträge haben dauerhafte, zitierbare Adressen:

| Adresse | Inhalt |
|---|---|
| `/KB-E`, `/KB-E2_GB-C`, `/KB-E2`, `/GB-C`, `/GB-D`, `/GB-E` | Bandübersicht mit Seiten und Konkordanz |
| `/KB-E/013` | Seite (Seitenzahl wie in den Eintrags-IDs: KB-E, KB-E2, GB-C dreistellig, GB-D, GB-E vierstellig) |
| `/KB-E/013-3` | Eintrag (zeigt die Seite und springt zum Eintrag) |
| `/KB-E2/527-1`, `/KB-E2/021-1`, `/KB-E/527-1` | derselbe Eintrag: KB-E2 in der Zählung von KB-E (kanonisch), nach Scan des gebundenen Bandes, oder als KB-E |
| `?ansicht=formular` | Formularansicht |
| `/projekt`, `/edition`, `/edition/seitenkonkordanz`, `/auswertung/…`, `/workflows/…`, `/hilfsmittel/…`, `/impressum`, `/datenschutz` | Info-Seiten aus `pages/*.md` |
| `/haeuser`, `/haeuser/DB0070` | Liste der Hausbiografien, einzelne Biografie (aus dem Repository `daten`) |
| `/suche?person=…` | Suche |

Alte Adressen (`viewer.html?e=…#…`, `viewer.html?entry=…`, `info.html?p=…`, `search.html?…`) leiten auf die neuen weiter.
`404.html` korrigiert Schreibvarianten wie `/kb-e/13` oder `/KB-E/013/`.

## Aufbau

Die Website wird bei jedem Push auf `main` von `build/build.py` erzeugt (`.github/workflows/deploy.yml`)
und als Ordner `_site/` veröffentlicht. Für jede Seite und jeden Eintrag entsteht eine eigene HTML-Datei
mit Titel, `canonical`-Link und dem Text für Suchmaschinen; der Viewer (`js/viewer.js`) lädt dann wie bisher
die TEI-Datei aus `data/`.

```
/
├── index.html, suche.html, 404.html   von Hand gepflegt, werden kopiert
├── build/
│   ├── build.py                       erzeugt _site/
│   ├── model.py                       Seiten- und Eintragsmodell aus den TEI-Dateien
│   ├── serve.py                       lokaler Testserver mit GitHub-Pages-Verhalten
│   └── abschnitte.py                  einmalig: Jahresangaben aus den internen Dateien
├── css/, js/, lib/                    werden kopiert
├── data/
│   ├── KB-E.xml, KB-E2_GB-C.xml, GB-D.xml, GB-E.xml   TEI-Edition
│   ├── search-index.json              erzeugt von build-search-index.py
│   ├── abschnitte.csv                 Jahr jedes zeitlichen Abschnitts (erzeugt von build/abschnitte.py)
│   ├── konkordanz/*.csv               Seitenkonkordanz (aus medieval-vienna/gesamt übernommen)
│   └── preise/preise.{csv,xlsx}       Preistabelle (aus medieval-vienna/gesamt, analyse/preise, Stand 16.12.2026)
└── pages/                             Markdown-Infoseiten
```

Die Hausbiografien kommen aus dem Repository `mapping-medieval-vienna/daten`
(`haeuser/biografien/*.md`). Nach Änderungen dort muss die Website neu gebaut werden:
unter *Actions → Deploy to GitHub Pages → Run workflow*.

Die TEI-Dateien der Website haben an den zeitlichen Abschnitten keine Jahresangabe. Sie steht in
`data/abschnitte.csv`, einmalig aus den internen Formular-Dateien übernommen (`<note>`, bei GB-C und
GB-D aus der Überschrift gelesen). Der Build ordnet die Zeilen über die Reihenfolge der Abschnitte zu
und warnt, wenn der erste Eintrag eines Abschnitts nicht passt. Wenn neue TEI-Dateien die Jahresangaben
selbst enthalten, kann die Tabelle entfallen.

## Offene Punkte

- Im statischen Text der Seiten die vollständige Formularansicht ausgeben, mit Zeilenumbrüchen.
- Der Viewer baut für einzelne Einträge im Browser ein eigenes TEI zusammen; das sollte überdacht werden.
- Zitierlink auch auf den Hausbiografien, sobald die Haus-IDs feststehen.
- Angaben zu Urheberschaft und Lizenz in den einzelnen HTML-Dateien und in den TEI-Dateien?

## Lokale Entwicklung

```bash
git clone https://github.com/mapping-medieval-vienna/daten ../daten
pip install markdown-it-py
python3 build/build.py --daten ../daten
python3 build/serve.py
```

Dann im Browser `http://localhost:8000/KB-E/013-3`. `serve.py` löst Adressen wie GitHub Pages auf
(`/KB-E/013` → `KB-E/013.html`); `python3 -m http.server` kann das nicht.

## Deployment

Push auf `main` löst den Build und die Veröffentlichung aus. Einmalige Einrichtung unter
*Settings → Pages*: Source **GitHub Actions**.

## Suchindex aktualisieren

Nach Änderungen an den TEI-Dateien muss der Suchindex neu erzeugt werden:

```bash
python3 build-search-index.py
```

## Infoseiten bearbeiten

Die Infoseiten sind Markdown-Dateien in `pages/`. Neue Seiten müssen in `INFO` in `build/build.py`
eingetragen werden. Seiten, die nur eine Überschrift enthalten, werden als „in Vorbereitung“ angezeigt.
Links im alten Format (`info.html?p=…`, `viewer.html?…`) werden beim Bauen umgeschrieben.

## Abhängigkeiten

Alle Bibliotheken sind lokal eingebunden, kein CDN:

- [OpenSeadragon 4.1](https://openseadragon.github.io/) – IIIF-Faksimile-Viewer
- [markdown-it-py](https://markdown-it-py.readthedocs.io/) – beim Bauen
