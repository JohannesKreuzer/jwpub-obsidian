# jwpub-obsidian

Ein Skill für Claude, der `.jwpub`-Dateien direkt in bereinigte Obsidian-Notizen umwandelt.

- Titel, Reihenfolge und Dokument-IDs aus der Datenbank der `.jwpub`-Datei
- Bibelstellen und Publikationen als `https://www.jw.org/finder`-Links, Verweise innerhalb der Publikation als Wikilinks
- Stundenpläne als Tabelle mit einem Ordner pro Wochentag (deutsche Wochentage)
- Überschriften, verschachtelte Listen und Tabellen; Bilder auf Wunsch

Das Repository enthält keine Publikationen oder Auszüge daraus. Bitte beim Weitergeben der erzeugten Notizen die Nutzungsbedingungen von jw.org beachten. Dies ist kein offizielles Projekt von Jehovas Zeugen.

## Installation

Als Plugin: diesen Ordner als ZIP in den Claude-Einstellungen hochladen. Oder in Claude Code nur den Skill kopieren:

```bash
cp -R skills/jwpub-obsidian ~/.claude/skills/
```

## Direkt verwenden

Benötigt Python 3, `beautifulsoup4` und entweder das Paket `cryptography` oder das Programm `openssl`.

```bash
python3 skills/jwpub-obsidian/scripts/convert.py --out ausgabe --zip publikation.jwpub
```

| Option | Wirkung |
| --- | --- |
| `--folder-name NAME` | Name des Ordners |
| `--tags a,b` | zusätzliche Tags |
| `--images` | Bilder übernehmen |
| `--links jworg\|jwpub\|jwlibrary` | Linkform (Standard: `jworg`) |
| `--titles titel.json` | Titel überschreiben |
| `--overwrite` | vorhandenen Zielordner vollständig ersetzen |

## Herkunft

Das Lesen und Entschlüsseln der `.jwpub`-Dateien ist angelehnt an [jwpub-toolkit](https://github.com/thenights20/jwpub-toolkit) von Dario Ragusa (MIT-Lizenz, siehe `skills/jwpub-obsidian/scripts/LICENSE-jwpub-toolkit.txt`).

## Lizenz

MIT, siehe [LICENSE](LICENSE). Für die aus jwpub-toolkit übernommenen Teile gilt dessen MIT-Lizenz mit dem dort genannten Urheber.
