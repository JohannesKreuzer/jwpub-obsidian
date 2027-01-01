---
name: jwpub-obsidian
description: "Converts .jwpub files (JW Library publications, schools, lessons, course material, schedules; German, English and other languages) directly into clean Obsidian notes, with https://www.jw.org/finder links, wikilinks within the publication, a schedule table (days as columns), one folder per weekday, and a ZIP. Use when a .jwpub file is uploaded or mentioned and should be converted, exported, or brought into Obsidian, Markdown, notes, or a vault."
license: MIT
compatibility: Requires Python 3.9+, beautifulsoup4, and either the cryptography package or the openssl program. No internet access needed once these are present.
---

# JWPUB files → Obsidian notes

The user provides one or more `.jwpub` files. Other input (such as HTML exports) is not supported; ask for the `.jwpub` file instead. The user wants an Obsidian folder that can be dragged straight into a vault. Reply in the user's language.

Below, `<skill>` is the folder that contains this `SKILL.md`. These instructions only assume that you can read files and run shell commands. If your environment cannot do that, say so and give the user the command to run themselves.

## Steps

1. **Do not retype files by hand.** The script `scripts/convert.py` handles parsing, cleanup, links, schedule, folders, back links and ZIP in one run. Manual work leads to inconsistencies across 20+ files.

2. **Choose a folder name.** Short and readable, based on the topic (e.g. `Elders School`, `Pionierdienstschule`). Without `--folder-name` the folder is named after the schedule or the publication.

3. **Run the script** (it only reads the originals, never changes them):
   ```bash
   python3 -I <skill>/scripts/convert.py --out <output folder> \
     --folder-name "<folder>" --tags "<topic>,<course>" --zip <file>.jwpub
   ```
   `<output folder>` is a temporary or writable folder, not the vault itself. Copy the result into the vault afterwards. On Windows the command is usually `py -3` instead of `python3`.

   Requires `beautifulsoup4` plus either the Python package `cryptography` **or** the program `openssl` (the script uses whichever is present). If something is missing, create `python3 -m venv <venv>` and run `pip install -r <skill>/scripts/requirements.txt` in it.

   Options:
   - `--lang auto` (default) | `de` | `en` – language of the generated labels (schedule, back links, property names). `auto` uses German for German publications and English for all others. The publication text itself is never translated. Only set this if the user wants labels in the other language
   - `--links jworg` (default: `https://www.jw.org/finder?…` for Bible verses and publications, in the publication's language) | `jwpub` (keep originals) | `jwlibrary` (old `jwlibrary://` scheme; no longer works with the current JW Library app, only on explicit request)
   - `--images` – copy images from the `.jwpub` and embed them. Without it the script only reports how many there are. Publications with many images produce large folders (60 MB and more), so ask first
   - `--overwrite` – **completely replace** an existing output folder. Without it the script stops if the folder exists. Only use it for your own output folder, never for a vault folder containing the user's notes
   - `--titles titles.json` – titles by lesson number, see step 4

4. **Check titles.** Titles are stored with correct capitalization in the database, so usually nothing needs doing. If the script prints `NOTE: Titles in ALL CAPS …`, or a title should be different, write a `titles.json` and run the script again with `--overwrite`:
   ```json
   {"1": "Learn From and Draw Close to Jehovah", "2": "Learn From and Follow the Christ"}
   ```
   The numbers are the lesson numbers (`lesson` or `lektion` in the frontmatter).

5. **Read the script output.** It reports broken wikilinks and remaining jwpub links. These should be `none` and `0`; otherwise fix the cause before delivering.

6. **Look at a sample** – one lesson and, if present, the schedule note: lists indented, no punctuation inside link text, callouts for notes and references.

7. **Deliver:** provide the ZIP as a file or download or, if you are working on the user's computer, state its path. Then summarize briefly: number of notes, folder structure, link form, anything unusual (nearly empty lessons, references to several documents, links to another language). Mention in one sentence that paragraph ranges (`par=6-7`) should be tested once.

## What the script creates

Labels are shown as English / German.

**With a schedule** (recognized by German or English weekdays as `<h2>` headings):
```
<folder>/
├── 00 Schedule.md           table: days as columns, time blocks as rows
├── 01-Monday/01 ….md
├── 02-Tuesday/…
└── …
```
- Rows: Morning I/II, Afternoon I/II, with Break or Lunch break (gap ≥ 30 min.) in between. Several lessons in one block are stacked in one cell. 12-hour times (1:00 after 12:00) are sorted correctly and shown as in the original.
- Cell: time, wikilink to the lesson, "(m)" for media, extra text (e.g. video lecture), link "JW Library", instructor. Instructor numbers are left out.
- Lessons are matched to the schedule by the document ID in the schedule's links.
- Each lesson starts with `← [[00 Schedule|Back to schedule]]` / `← [[00 Stundenplan|Zurück zum Stundenplan]]`.

**Without a schedule:** a flat folder with `00 Overview.md` / `00 Übersicht.md` (numbered list of wikilinks).

**Each lesson:**
- Frontmatter: `title`, `lesson` / `lektion`, `edition` / `stand` (e.g. 10/25), `code` (e.g. scels 801610), `day` / `tag`, `tags`.
- `##` sections; "None" / "Keine" as an italic line below the heading.
- Class `se` → bullet; `s5`/`sy`, `s6`, `s7` … → one level deeper each; lists (`li`) likewise. All other paragraphs (`sb`, `sa`, `si` …) → normal paragraph.
- Subheadings `h3` → `###`, tables → Markdown tables.
- Links to another document in the same `.jwpub` → wikilink to that note (school material is not on jw.org; the finder link ends up on the home page).
- "Note:" / "Hinweis:" → `> [!note]`, "References: …" / "Quellen: …" → `> [!info]` (empty ones are dropped).
- Soft hyphens removed, spaces and punctuation cleaned up, punctuation moved out of link text.

**File names** contain only letters, digits, spaces and `. _ -` (dash → " - ", `5:1` → `5.1`) so that desktop apps don't change them and wikilinks stay stable. The displayed title keeps the original characters.

## JWPUB format (background)

`.jwpub` = ZIP with `manifest.json` and `contents` (ZIP with an SQLite database and images). Table `Document`: `MepsDocumentId` (= `docid` in links), `Title`, `Content` (zlib + AES-128-CBC; key derived from `MepsLanguageIndex_Symbol_Year[_IssueTagNumber]`). Adapted from [jwpub-toolkit](https://github.com/thenights20/jwpub-toolkit) (MIT, license text in `scripts/LICENSE-jwpub-toolkit.txt`).

Limits: Schedules are only recognized in German and English (in other languages they remain a normal note). Footnotes and endnotes from separate tables, videos, and the bundled excerpts from cited publications are not included.

## Link formats (background)

`wtlocale` is the language code of the publication (`E` English, `X` German).

| Original | jw.org finder |
| --- | --- |
| `jwpub://b/NWTR/24:31:3-24:31:3` | `https://www.jw.org/finder?wtlocale=E&bible=24031003` |
| `jwpub://p/E:2020244/13-13` | `https://www.jw.org/finder?wtlocale=E&docid=2020244&par=13` |
| `jwpub://p/E:2013329/6-7` | `…&docid=2013329&par=6-7` |
| `jwpub://p/E:1101993037/35:852-44:236` | `…&docid=1101993037&par=35-44` |
| `jwpub://c/E:1001070150/3:12` (study note) | `https://www.jw.org/finder?wtlocale=E&bible=46003012&pub=nwtsty` (verse in the study Bible; book = document ID − 1001070104) |
| `jwpub://p/E:A/$p/E:B/…` | first document `A` only |

## Common follow-up requests

Solve these with options or a small post-processing step, without rebuilding the script:
- Keep the original jwpub links → `--links jwpub`
- Several `.jwpub` files in one folder → pass them all in one call so that numbering and links are consistent. Labels follow the language of the first file.
- Change a link from one language to another → only after asking, because the original links that way.
