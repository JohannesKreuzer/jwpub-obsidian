# jwpub-obsidian

Ein Skill für KI-Assistenten (ChatGPT, Codex, Grok Build, Gemini CLI, Claude und andere), der `.jwpub`-Dateien direkt in bereinigte Obsidian-Notizen umwandelt.

- Titel, Reihenfolge und Dokument-IDs aus der Datenbank der `.jwpub`-Datei
- Bibelstellen und Publikationen als `https://www.jw.org/finder`-Links, Verweise innerhalb der Publikation als Wikilinks
- Stundenpläne als Tabelle mit einem Ordner pro Wochentag (deutsche Wochentage)
- Überschriften, verschachtelte Listen und Tabellen; Bilder auf Wunsch

Das Repository enthält keine Publikationen oder Auszüge daraus. Bitte beim Weitergeben der erzeugten Notizen die Nutzungsbedingungen von jw.org beachten. Dies ist kein offizielles Projekt von Jehovas Zeugen.

## Installation

Der Skill folgt dem offenen Standard [Agent Skills](https://agentskills.io). Der Ordner `skills/jwpub-obsidian` ist für alle Programme derselbe, nur der Ablageort unterscheidet sich.

Zuerst das Repository holen:

```bash
git clone https://github.com/JohannesKreuzer/jwpub-obsidian.git
cd jwpub-obsidian
```

### Codex, ChatGPT-Desktop-App, Grok Build, Gemini CLI

Diese Programme lesen denselben persönlichen Ordner:

```bash
mkdir -p ~/.agents/skills && cp -R skills/jwpub-obsidian ~/.agents/skills/
```

Nur für ein Projekt: in Codex, Gemini CLI und im Agents Window von Grok Build nach `.agents/skills/` im Projekt kopieren, in der Terminal-Oberfläche von Grok Build nach `.grok/skills/`.

### Codex und ChatGPT als Plugin

```bash
codex plugin marketplace add JohannesKreuzer/jwpub-obsidian
codex plugin add jwpub-obsidian@jwpub-obsidian
```

Für die ChatGPT-Desktop-App genügt der erste Befehl: App neu starten und das Plugin im Plugin-Verzeichnis installieren. ChatGPT im Web und auf dem Handy unterstützt Skills nur über Plugins; ob ein selbst hinzugefügtes Plugin dort erscheint, hängt von Konto und Workspace ab.

### Claude Code

```bash
claude plugin marketplace add JohannesKreuzer/jwpub-obsidian
claude plugin install jwpub-obsidian@jwpub-obsidian
```

Oder nur den Skill kopieren:

```bash
mkdir -p ~/.claude/skills && cp -R skills/jwpub-obsidian ~/.claude/skills/
```

In der Claude-App: das Repository als ZIP herunterladen und als Plugin hochladen.

### Andere Programme

Unterstützt das Programm Agent Skills, den Ordner `skills/jwpub-obsidian` in dessen Skill-Ordner kopieren. Sonst das Repository öffnen (`AGENTS.md` verweist auf die Anleitung) oder den Assistenten bitten, `skills/jwpub-obsidian/SKILL.md` zu lesen und zu befolgen. Er muss Shell-Befehle ausführen können.

### Benutzen

> Wandle publikation.jwpub in Obsidian-Notizen um.

Falls der Skill nicht von selbst startet: in Codex mit `$jwpub-obsidian`, in ChatGPT mit `@` auswählen.

## Direkt verwenden

Benötigt Python 3.9+, `beautifulsoup4` und entweder das Paket `cryptography` oder das Programm `openssl`.

```bash
pip install -r skills/jwpub-obsidian/scripts/requirements.txt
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
