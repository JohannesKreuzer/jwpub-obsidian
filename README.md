# jwpub-obsidian

A skill for AI assistants (ChatGPT, Codex, Grok Build, Gemini CLI, Claude and others) that converts `.jwpub` files directly into clean Obsidian notes.

- Titles, order and document IDs from the database inside the `.jwpub` file
- Bible verses and publications as `https://www.jw.org/finder` links in the publication's language, links within the publication as wikilinks
- Schedules as a table with one folder per weekday (German and English)
- Headings, nested lists and tables; images on request
- Generated labels in German for German publications, in English for all others

This repository contains no publications or excerpts from them. Please follow the jw.org terms of use when sharing notes you create. This is not an official project of Jehovah's Witnesses.

## Installation

The skill follows the open [Agent Skills](https://agentskills.io) standard. The folder `skills/jwpub-obsidian` is the same for every program; only the location differs.

First get the repository:

```bash
git clone https://github.com/JohannesKreuzer/jwpub-obsidian.git
cd jwpub-obsidian
```

### Codex, ChatGPT desktop app, Grok Build, Gemini CLI

These programs read the same personal folder:

```bash
mkdir -p ~/.agents/skills && cp -R skills/jwpub-obsidian ~/.agents/skills/
```

For a single project: copy it to `.agents/skills/` in the project for Codex, Gemini CLI and the Agents Window of Grok Build, or to `.grok/skills/` for the terminal interface of Grok Build.

### Codex and ChatGPT as a plugin

```bash
codex plugin marketplace add JohannesKreuzer/jwpub-obsidian
codex plugin add jwpub-obsidian@jwpub-obsidian
```

For the ChatGPT desktop app the first command is enough: restart the app and install the plugin from the plugin directory. ChatGPT on the web and on mobile supports skills only through plugins; whether a plugin you added yourself appears there depends on your account and workspace.

### Claude Code

```bash
claude plugin marketplace add JohannesKreuzer/jwpub-obsidian
claude plugin install jwpub-obsidian@jwpub-obsidian
```

Or copy only the skill:

```bash
mkdir -p ~/.claude/skills && cp -R skills/jwpub-obsidian ~/.claude/skills/
```

In the Claude app: download the repository as a ZIP and upload it as a plugin.

### Other programs

If the program supports Agent Skills, copy `skills/jwpub-obsidian` into its skills folder. Otherwise open the repository (`AGENTS.md` points to the instructions) or ask the assistant to read and follow `skills/jwpub-obsidian/SKILL.md`. It must be able to run shell commands.

### Usage

> Convert publication.jwpub into Obsidian notes.

If the skill does not start by itself: select it with `$jwpub-obsidian` in Codex or with `@` in ChatGPT.

## Use without an assistant

Requires Python 3.9+, `beautifulsoup4` and either the `cryptography` package or the `openssl` program.

```bash
pip install -r skills/jwpub-obsidian/scripts/requirements.txt
python3 skills/jwpub-obsidian/scripts/convert.py --out output --zip publication.jwpub
```

| Option | Effect |
| --- | --- |
| `--lang auto\|de\|en` | language of generated labels (default: `auto`, from the publication) |
| `--folder-name NAME` | name of the folder |
| `--tags a,b` | additional tags |
| `--images` | include images |
| `--links jworg\|jwpub\|jwlibrary` | link form (default: `jworg`) |
| `--titles titles.json` | override titles |
| `--overwrite` | completely replace an existing output folder |

## Credits

Reading and decrypting `.jwpub` files is adapted from [jwpub-toolkit](https://github.com/thenights20/jwpub-toolkit) by Dario Ragusa (MIT license, see `skills/jwpub-obsidian/scripts/LICENSE-jwpub-toolkit.txt`).

## License

MIT, see [LICENSE](LICENSE). The parts adapted from jwpub-toolkit are covered by its MIT license and the copyright holder named there.
