---
name: jwpub-obsidian
description: "Wandelt .jwpub-Dateien (JW-Library-Publikationen, Schulungen, Lerneinheiten, Kursunterlagen, Stundenpläne) direkt in bereinigte Obsidian-Notizen um, mit https://www.jw.org/finder-Links, Wikilinks innerhalb der Publikation, Stundenplan-Tabelle (Tage als Spalten), Ordnern pro Wochentag und ZIP. Verwenden, sobald eine .jwpub-Datei hochgeladen oder genannt wird und konvertiert, exportiert oder in Obsidian, Markdown, Notizen oder einen „Vault“ übernommen werden soll. (English: converts .jwpub files into clean Obsidian Markdown notes.)"
license: MIT
compatibility: Benötigt Python 3.9+, beautifulsoup4 und entweder das Paket cryptography oder das Programm openssl. Kein Internetzugriff nötig, wenn beides vorhanden ist.
---

# JWPUB-Dateien → Obsidian-Notizen

Der Nutzer gibt eine oder mehrere `.jwpub`-Dateien an. Andere Eingaben (z. B. HTML-Exporte) werden nicht unterstützt; frage dann nach der `.jwpub`-Datei. Er möchte daraus einen Obsidian-Ordner, den er direkt in seinen Vault ziehen kann. Antworte in der Sprache des Nutzers.

`<skill>` steht unten für den Ordner, in dem diese `SKILL.md` liegt. Die Anleitung setzt nur voraus, dass du Dateien lesen und Shell-Befehle ausführen kannst. Geht das in deiner Umgebung nicht, sage das und nenne dem Nutzer den Befehl zum Selbstausführen.

## Ablauf

1. **Dateien nicht einzeln abtippen.** Das Skript `scripts/convert.py` erledigt Parsing, Bereinigung, Links, Stundenplan, Ordner, Zurück-Links und ZIP in einem Lauf. Handarbeit führt zu Inkonsistenzen zwischen 20+ Dateien.

2. **Ordnernamen festlegen.** Kurz und lesbar aus dem Thema ableiten (z. B. `Aeltestenschule`, `Pionierdienstschule`). Ohne `--folder-name` heißt der Ordner wie der Stundenplan bzw. die Publikation, sonst „JW Notizen“.

3. **Skript ausführen** (Uploads sind unveränderliche Originale; das Skript liest sie nur):
   ```bash
   python3 -I <skill>/scripts/convert.py --out <Ausgabeordner> \
     --folder-name "<Ordner>" --tags "<thema>,<kurs>" --zip <Datei>.jwpub
   ```
   `<Ausgabeordner>` ist ein temporärer bzw. beschreibbarer Ordner, nicht der Vault selbst. Das Ergebnis erst danach in den Vault kopieren. Unter Windows heißt der Befehl meist `py -3` statt `python3`.
   Benötigt `beautifulsoup4` und zusätzlich das Python-Paket `cryptography` **oder** das Programm `openssl` (das Skript nimmt, was da ist). Fehlt etwas: `python3 -m venv <venv>` anlegen und darin `pip install -r <skill>/scripts/requirements.txt` ausführen.
   Optionen:
   - `--links jworg` (Standard: `https://www.jw.org/finder?…` für Bibelstellen und Publikationen) | `jwpub` (Original behalten) | `jwlibrary` (altes Schema `jwlibrary://`; funktioniert mit der neuen JW-Library-App nicht mehr, nur auf ausdrücklichen Wunsch)
   - `--images` – Bilder aus der `.jwpub` nach `Medien/` kopieren und einbetten. Ohne die Option meldet das Skript nur die Anzahl; bei vielen Bildern wird der Ordner groß (S-34: 66 MB), also vorher fragen
   - `--overwrite` – vorhandenen Zielordner **vollständig ersetzen**. Ohne die Option bricht das Skript ab, wenn er existiert. Nur für den eigenen Ausgabeordner verwenden, nie für einen Ordner im Vault mit eigenen Notizen
   - `--titles titel.json` – Titel pro Lektionsnummer, siehe Schritt 4

4. **Titel prüfen.** Die Titel stehen richtig geschrieben in der Datenbank, hier ist meist nichts zu tun. Meldet das Skript `HINWEIS: Titel in GROSSBUCHSTABEN …` oder soll ein Titel anders lauten, schreibst du eine `titel.json` und lässt das Skript mit `--overwrite` erneut laufen:
   ```json
   {"1": "Komme Jehova näher und lerne von ihm", "2": "Folge dem Christus und lerne von ihm"}
   ```
   Die Nummern sind die Lektionsnummern (`lektion` im Frontmatter).

5. **Ausgabe des Skripts lesen.** Es meldet defekte Wikilinks und verbliebene jwpub-Links. Beides sollte „keine“ bzw. 0 sein; sonst Ursache beheben, bevor du lieferst.

6. **Stichprobe ansehen** – eine Lektion und ggf. `00 Stundenplan.md` überfliegen: Listen eingerückt, Links ohne Satzzeichen im Linktext, Kästen für Hinweis/Quellen.

7. **Liefern:** das ZIP als Datei bzw. Download bereitstellen oder, wenn du auf dem Rechner des Nutzers arbeitest, den Pfad nennen. Danach kurz zusammenfassen: Anzahl Notizen, Ordnerstruktur, Linkform, Auffälligkeiten (fast leere Lektionen, Verweise auf mehrere Dokumente, fremdsprachige Links wie `wtlocale=E`). Ein Satz, dass Absatzbereiche (`par=6-7`) einmal getestet werden sollten.

## Was das Skript erzeugt

**Mit Stundenplan** (erkannt an `<h2>`-Wochentagen):
```
<Ordner>/
├── 00 Stundenplan.md        Tabelle: Tage als Spalten, Zeitblöcke als Zeilen
├── 01-Montag/01 ….md
├── 02-Dienstag/…
└── …
```
- Zeilen: Vormittag I/II, Nachmittag I/II, dazwischen Pause bzw. Mittagspause (Lücke ≥ 30 Min.). Mehrere Lektionen in einem Block stehen untereinander in einer Zelle.
- Zelle: Uhrzeit, Wikilink zur Lektion, „(m)“ für Medien, Zusatz (z. B. Videovortrag), Link „JW Library“, Lehrer. Lehrernummern werden weggelassen.
- Zuordnung Lektion ↔ Stundenplan über die Dokument-ID im Link des Stundenplans.
- Jede Lektion beginnt mit `← [[00 Stundenplan|Zurück zum Stundenplan]]`.

**Ohne Stundenplan:** flacher Ordner mit `00 Übersicht.md` (nummerierte Wikilink-Liste).

**Jede Lektion:**
- Frontmatter: `title`, `lektion`, `stand` (z. B. 10/25), `code` (z. B. scels 801610), `tag`, `tags`.
- `##`-Abschnitte; „keine/keines“ als kursive Zeile darunter.
- Klasse `se` → Aufzählungspunkt; `s5`/`sy`, `s6`, `s7` … → je eine Stufe tiefer; Listen (`li`) ebenso. Alle übrigen Absätze (`sb`, `sa`, `si` …) → normaler Absatz.
- Zwischenüberschriften `h3` → `###`, Tabellen → Markdown-Tabellen.
- Verweise auf ein anderes Dokument derselben `.jwpub` → Wikilink auf die Notiz (Schulungsunterlagen gibt es auf jw.org nicht, der Finder-Link landet dort auf der Startseite).
- „Hinweis:“ → `> [!note]`, „Quellen: …“ → `> [!info]` (leere Quellen entfallen).
- Weiche Trennzeichen entfernt, Leerzeichen/Satzzeichen bereinigt, Satzzeichen aus Linktexten nach außen gezogen.

**Dateinamen** enthalten nur Buchstaben, Ziffern, Leerzeichen und `. _ -` (Gedankenstrich → „ - “, `5:1` → `5.1`), damit die Desktop-App sie nicht verändert und Wikilinks stabil bleiben. Der Anzeigetitel behält die Originalzeichen.

## JWPUB-Format (zum Nachvollziehen)

`.jwpub` = ZIP mit `manifest.json` und `contents` (ZIP mit SQLite-Datenbank und Bildern). Tabelle `Document`: `MepsDocumentId` (= `docid` im Link), `Title`, `Content` (zlib + AES-128-CBC; Schlüssel aus `MepsLanguageIndex_Symbol_Year[_IssueTagNumber]`). Angelehnt an [jwpub-toolkit](https://github.com/thenights20/jwpub-toolkit) (MIT, Lizenztext in `scripts/LICENSE-jwpub-toolkit.txt`).

Grenzen: Der Stundenplan wird nur mit deutschen Wochentagen erkannt (sonst bleibt er eine normale Notiz). Fuß-/Endnoten aus eigenen Tabellen, Videos und die mitgelieferten Auszüge zitierter Publikationen werden nicht übernommen.

## Linkformate (zum Nachvollziehen)

| Original | jw.org-Finder |
| --- | --- |
| `jwpub://b/NWTR/24:31:3-24:31:3` | `https://www.jw.org/finder?wtlocale=X&bible=24031003` |
| `jwpub://p/X:2020244/13-13` | `https://www.jw.org/finder?wtlocale=X&docid=2020244&par=13` |
| `jwpub://p/X:2013329/6-7` | `…&docid=2013329&par=6-7` |
| `jwpub://p/X:1101993037/35:852-44:236` | `…&docid=1101993037&par=35-44` |
| `jwpub://c/X:1001070150/3:12` (Studienanmerkung) | `https://www.jw.org/finder?wtlocale=X&bible=46003012&pub=nwtsty` (Vers in der Studienbibel; Buch = Dokument-ID − 1001070104) |
| `jwpub://p/X:A/$p/X:B/…` | nur erstes Dokument `A` |

## Wünsche, die bisher kamen

Solche Folgewünsche lassen sich mit Optionen oder einer kleinen Nachbearbeitung lösen, ohne das Skript umzubauen:
- Originale jwpub-Links behalten → `--links jwpub`
- Mehrere `.jwpub`-Dateien in einem Ordner → alle zusammen in einem Aufruf übergeben, damit Nummerierung und Links stimmen.
- Link mit `wtlocale=E` auf Deutsch umstellen → nur nach Rückfrage, weil das Original so verlinkt.
