# Preise

Viele Einträge der Grundbücher nennen den Preis, um den ein Haus den Besitzer wechselte, und die Gebühr, die dafür an das Grundbuch zu zahlen war. Wir haben beides für alle Einträge der Edition erfasst und in eine einheitliche Rechnungseinheit umgerechnet. Die Tabelle ist ein Arbeitsstand, die Auswertung hat gerade erst begonnen.

## Daten

- [preise.xlsx](/data/preise/preise.xlsx) (Excel)
- [preise.csv](/data/preise/preise.csv) (CSV, UTF-8)

Stand: 16. Dezember 2026. Erstellt von Wolfgang Schmidle.

Die Tabelle hat eine Zeile für jeden der 9.579 Einträge der Edition (1420–1517). 4.522 Einträge nennen einen Preis, 287 weitere eine Summe ohne Betrag („umb ain Summa gelts“). 8.876 Einträge nennen eine Gebühr.

Zitiervorschlag:

> Wolfgang Schmidle, Preise in den Wiener Grundbüchern 1420–1517, in: Mapping Medieval Vienna, https://mapping-medieval-vienna.github.io/auswertung/preise (Stand: 16.12.2026).

## Spalten

| Spalte | Inhalt |
|---|---|
| eintrag | Band und Eintrag, wie in der Edition, z. B. KB-E 005-1 (Adresse: https://mapping-medieval-vienna.github.io/KB-E/005-1) |
| haus | Haus-ID, oder keine_id |
| lage | Lage des Hauses, vereinheitlicht |
| jahr | Jahr des Eintrags |
| hypothek | ja, wenn der Eintrag Belastungen des Hauses nennt (Grunddienst, Burgrecht) |
| typen | Art des Geschäfts nach dem Formular: kauf, überschreibung, schenkung, erbe, kredit. Die Gewerbücher formulieren einen Kauf aus Sicht der Käufer („mit kauf an sy komen“), die Kaufbücher aus Sicht der Verkäufer („hat verkaufft“); die Tabelle nennt beides kauf |
| gebühr | Gebühr wie im Eintrag angegeben, in Pfund, Schilling und Pfennig |
| std-geb | Gebühr in Pfennig |
| preis | Preis wie im Eintrag angegeben, in Zahlen |
| std-preis | Preis in Pfund |
| verhältnis | Preis geteilt durch Gebühr, beides in Pfennig |
| original | Preisangabe im Wortlaut des Eintrags |

## Währungen und Umrechnung

- 1 Pfund (tl.) = 8 Schilling (s.) = 240 Pfennig (d.), Wiener Pfennige.
- Preise in Gulden (G; UG ungarische, RG rheinische Gulden) sind in std-preis vorläufig einheitlich mit 1 Gulden = 1⅓ Pfund (320 Pfennig) umgerechnet. Das ist eine Vereinfachung: Der Kurs war nicht konstant, und die Kursangaben in den Grundbüchern weichen davon ab (siehe unten).
- Nennt ein Eintrag mehrere Beträge („1700 tl. / 2100 tl.“), ist std-preis ihr Mittelwert.
- na: Der Eintrag nennt keinen Betrag.
- Ein Ausrufezeichen oder Fragezeichen nach dem Preis markiert eine unsichere oder auffällige Angabe.

## Wechselkurse in den Grundbüchern

Einige Einträge nennen ausdrücklich, wie ein Gulden in Pfennig gerechnet wird. In den Bänden dieser Edition sind es nur sechs, alle in Gewerbuch E. Mehr Angaben enthält das [Satzbuch CD](https://grundbuecher.acdh.oeaw.ac.at/) (Edition des Austrian Centre for Digital Humanities), meist als Alternative zum Preis in Gulden („oder aber fur yeden guldein …“). Alle betreffen ungarische Gulden, außer Satzbuch CD 01777 (Gulden ohne Zusatz).

| Eintrag | Datum | 1 Gulden = | Wortlaut |
|---|---|---|---|
| [Satzbuch CD 01096](https://grundbuecher.acdh.oeaw.ac.at/e01096_1444-07-13.html) | 1444-07-13 | 7 s. (210 d.) | fur yeden guldein siben schilling Wienner pfening |
| [Satzbuch CD 01833](https://grundbuecher.acdh.oeaw.ac.at/e01833_1445-09-27.html) | 1445-09-27 | 7 s. (210 d.) | fur ieden gulden vii s. Wiener d. |
| [Satzbuch CD 01847](https://grundbuecher.acdh.oeaw.ac.at/e01847_1450-07-27.html) | 1450-07-27 | 7 s. (210 d.) | fur yeden gulden siben schilling Wienner phening |
| [Satzbuch CD 01448](https://grundbuecher.acdh.oeaw.ac.at/e01448_1453-04-30.html) | 1453-04-30 | 7½ s. (225 d.) | ainen yeden guldein fur achtthalben schilling phenning zu raitten |
| [Satzbuch CD 01777](https://grundbuecher.acdh.oeaw.ac.at/e01777_1454-03-22.html) | 1454-03-22 | Tageskurs | fur yeden gulden funf Wienner munss als der dieselbig zeit gankch hat |
| [Satzbuch CD 00747](https://grundbuecher.acdh.oeaw.ac.at/e00747_1455-12-03.html) | 1455-12-03 | 7½ s. (225 d.) schwarze Münze | fur yeden gulden achthalben schilling pfening der swarczen münss |
| [Satzbuch CD 00082](https://grundbuecher.acdh.oeaw.ac.at/e00082_1457-08-06.html) | 1457-08-06 | 1 tl. 4 d. (244 d.) | für yeden benanten guldein ain phunt und vir phenig |
| [Satzbuch CD 00817](https://grundbuecher.acdh.oeaw.ac.at/e00817_1461-05-22.html) | 1461-05-22 | Tageskurs | so vil Wienner phening, als dann der guldein zu denselben zeiten gängk hat |
| [Satzbuch CD 01741](https://grundbuecher.acdh.oeaw.ac.at/e01741_1468-02-17.html) | 1468-02-17 | Tageskurs | so vil munss als er dieselb zeit gilt |
| [GB-E 0272-2](/GB-E/0272-2) | 1482 | 10 s. 10 d. (310 d.)? | den guldein per x s. x |
| [GB-E 0314-2](/GB-E/0314-2) | 1485-07-01 | 10 s. 10 d. (310 d.)? | den gulden per x s. x |
| [GB-E 0500-1](/GB-E/0500-1) | 1492 | 10 s. 20 d. (320 d.) | den gulden gerait umb x s. xx d. |
| [GB-E 0531-1](/GB-E/0531-1) | 1494 | 10 s. 20 d. (320 d.) | lxxx gulden hunngrisch i per x s. xx d. |
| [GB-E 0688-1](/GB-E/0688-1) | 1498 | 1 tl. 80 d. (320 d.) | fur yeden guldein ain phund und achczigk phening |
| [GB-E 0851-1](/GB-E/0851-1) | 1503 | 11 s. (330 d.) | Aindlef schilling phening fur ainen unngrisch guldein |

„x s. x“ ohne Einheit ist als 10 s. 10 d. gelesen. Die einheitliche Umrechnung in std-preis (320 d.) passt also nur für die 1490er Jahre; in den 1440er Jahren galt ein Gulden nur rund zwei Drittel davon.

## Änderungen

Gegenüber dem Stand vom 6. Januar 2026:

- typen: verkauf zu kauf vereinheitlicht.

Gegenüber dem Stand vom 20. November 2025:

- Lageangaben vervollständigt (115 Einträge).
- Preise korrigiert: [GB-D 0008-2](/GB-D/0008-2) und [GB-D 0052-5](/GB-D/0052-5) 400 statt 4000 tl.; [GB-D 0983-2](/GB-D/0983-2) 250 statt 25000 UG; [GB-D 1122-3](/GB-D/1122-3) 475 statt 4075 tl.; [GB-E 0820-1](/GB-E/0820-1) 1700 / 2100 statt 1700 / 2001 tl.; bei [KB-E 358-3](/KB-E/358-3) entfällt das Fragezeichen.
