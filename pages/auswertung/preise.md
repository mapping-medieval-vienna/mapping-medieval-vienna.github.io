# Preise

Viele Einträge der Grundbücher nennen den Preis, um den ein Haus den Besitzer wechselte, und die Gebühr, die dafür an das Grundbuch zu zahlen war. Wir haben beides für alle Einträge der Edition erfasst und in eine einheitliche Rechnungseinheit umgerechnet. Die Tabelle ist ein Arbeitsstand, die Auswertung hat gerade erst begonnen.

## Daten

- [preise.xlsx](/data/preise/preise.xlsx) (Excel)
- [preise.csv](/data/preise/preise.csv) (CSV, UTF-8)

Stand: 6. Januar 2026. Erstellt von Wolfgang Schmidle.

Die Tabelle hat eine Zeile für jeden der 9.579 Einträge der Edition (1420–1517). 4.522 Einträge nennen einen Preis, 287 weitere eine Summe ohne Betrag („umb ain Summa gelts“). 8.876 Einträge nennen eine Gebühr.

Zitiervorschlag:

> Wolfgang Schmidle, Preise in den Wiener Grundbüchern 1420–1517, in: Mapping Medieval Vienna, https://mapping-medieval-vienna.github.io/auswertung/preise (Stand: 6.1.2026).

## Spalten

| Spalte | Inhalt |
|---|---|
| eintrag | Band und Eintrag, wie in der Edition, z. B. KB-E 005-1 (Adresse: https://mapping-medieval-vienna.github.io/KB-E/005-1) |
| haus | Haus-ID, oder keine_id |
| lage | Lage des Hauses, vereinheitlicht |
| jahr | Jahr des Eintrags |
| hypothek | ja, wenn der Eintrag Belastungen des Hauses nennt (Grunddienst, Burgrecht) |
| typen | Art des Geschäfts nach dem Formular: verkauf, kauf, überschreibung, schenkung, erbe, kredit |
| gebühr | Gebühr wie im Eintrag angegeben, in Pfund, Schilling und Pfennig |
| std-geb | Gebühr in Pfennig |
| preis | Preis wie im Eintrag angegeben, in Zahlen |
| std-preis | Preis in Pfund |
| verhältnis | Preis geteilt durch Gebühr, beides in Pfennig |
| original | Preisangabe im Wortlaut des Eintrags |

## Währungen und Umrechnung

- 1 Pfund (tl.) = 8 Schilling (s.) = 240 Pfennig (d.), Wiener Pfennige.
- Preise in Gulden (G; UG ungarische, RG rheinische Gulden) sind mit 1 Gulden = 1⅓ Pfund umgerechnet.
- Nennt ein Eintrag mehrere Beträge („1700 tl. / 2100 tl.“), ist std-preis ihr Mittelwert.
- na: Der Eintrag nennt keinen Betrag.
- Ein Ausrufezeichen oder Fragezeichen nach dem Preis markiert eine unsichere oder auffällige Angabe.

## Änderungen

Gegenüber dem Stand vom 20. November 2025:

- Lageangaben vervollständigt (115 Einträge).
- Preise korrigiert: [GB-D 0008-2](/GB-D/0008-2) und [GB-D 0052-5](/GB-D/0052-5) 400 statt 4000 tl.; [GB-D 0983-2](/GB-D/0983-2) 250 statt 25000 UG; [GB-D 1122-3](/GB-D/1122-3) 475 statt 4075 tl.; [GB-E 0820-1](/GB-E/0820-1) 1700 / 2100 statt 1700 / 2001 tl.; bei [KB-E 358-3](/KB-E/358-3) entfällt das Fragezeichen.
