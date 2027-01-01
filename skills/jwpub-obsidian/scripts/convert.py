#!/usr/bin/env python3
"""Convert .jwpub files into clean Obsidian notes.

Usage:
  python3 convert.py --out <output folder> [--lang auto|de|en]
                     [--links jworg|jwpub|jwlibrary] [--titles titles.json]
                     [--folder-name NAME] [--tags a,b] [--zip]
                     [--images] [--overwrite] FILE.jwpub ...

- Titles, order and document IDs come from the database inside the .jwpub file.
- Generated labels are German for German publications and English for all others
  (override with --lang).
- A schedule is recognized when its <h2> headings are German or English weekdays.
  Result: a table with days as columns, one folder per weekday, back links.
- titles.json (optional): {"2": "Learn From and Draw Close to Jehovah", ...}
  overrides titles by lesson number.
"""
import argparse, hashlib, io, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, zipfile, zlib
try:
    from bs4 import BeautifulSoup, NavigableString
except ImportError:
    sys.exit("ERROR: The Python package 'beautifulsoup4' is missing (pip install beautifulsoup4).")

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag",
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Labels written into the notes
LABELS = {
    "de": {"schedule": "Stundenplan", "overview": "Übersicht", "back": "Zurück zum Stundenplan",
           "morning": "Vormittag", "afternoon": "Nachmittag", "break": "Pause", "lunch": "Mittagspause",
           "sources": "Quellen", "legend": "Legende", "media": "Medien", "notes": "JW Notizen",
           "document": "Dokument", "lesson": "lektion", "edition": "stand", "day": "tag"},
    "en": {"schedule": "Schedule", "overview": "Overview", "back": "Back to schedule",
           "morning": "Morning", "afternoon": "Afternoon", "break": "Break", "lunch": "Lunch break",
           "sources": "References", "legend": "Legend", "media": "Media", "notes": "JW Notes",
           "document": "Document", "lesson": "lesson", "edition": "edition", "day": "day"},
}
# MepsLanguageIndex -> language code in jw.org links
LOCALES = {0: "E", 1: "S", 2: "X", 3: "F", 4: "I"}

# ---------------------------------------------------------------- Read JWPUB
# Adapted from https://github.com/thenights20/jwpub-toolkit
# (MIT, Copyright (c) 2025 Dario Ragusa), see LICENSE-jwpub-toolkit.txt
JWPUB_XOR = bytes.fromhex("11cbb5587e32846d4c26790c633da289f66fe5842a3a585ce1bc3a294af5ada7")

def aes_cbc_decrypt(key, iv, blob):
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    except ImportError:
        if not shutil.which("openssl"):
            sys.exit("ERROR: Reading .jwpub needs the Python package 'cryptography' or the program 'openssl'.")
        return subprocess.run(["openssl", "enc", "-d", "-aes-128-cbc", "-nopad", "-K", key.hex(), "-iv", iv.hex()],
                              input=blob, stdout=subprocess.PIPE, check=True).stdout
    d = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return d.update(blob) + d.finalize()

def read_jwpub(path):
    """-> (publication title, [{id, docid, title, html}], media ZIP, language code)"""
    try:
        with zipfile.ZipFile(path) as outer:
            pub = json.loads(outer.read("manifest.json"))["publication"]
            inner = zipfile.ZipFile(io.BytesIO(outer.read("contents")))
        raw = inner.read(pub["fileName"])
    except (zipfile.BadZipFile, KeyError, ValueError) as e:
        sys.exit(f"ERROR: {path} is not a readable .jwpub file ({e}).")
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "pub.db")
        with open(db, "wb") as fh:
            fh.write(raw)
        con = sqlite3.connect(db)
        try:
            lang, symbol, year, issue = con.execute(
                "SELECT MepsLanguageIndex, Symbol, Year, COALESCE(IssueTagNumber, 0) FROM Publication LIMIT 1").fetchone()
            rows = con.execute("SELECT DocumentId, MepsDocumentId, Title, Content FROM Document ORDER BY DocumentId").fetchall()
        finally:
            con.close()
    parts = [lang, symbol, year] + ([issue] if int(issue) else [])
    digest = hashlib.sha256("_".join(map(str, parts)).encode("utf-8")).digest()
    key = bytes(a ^ b for a, b in zip(digest, JWPUB_XOR))
    docs = []
    for did, meps, title, blob in rows:
        if not blob:
            print(f"NOTE: Document {did} ({title}) has no content and is skipped.")
            continue
        try:
            html = zlib.decompress(aes_cbc_decrypt(key[:16], key[16:], bytes(blob))).decode("utf-8")
        except (zlib.error, ValueError, subprocess.CalledProcessError) as e:
            sys.exit(f"ERROR: {path}: document {did} ({title}) cannot be decrypted ({e}).")
        docs.append({"id": did, "docid": str(meps), "title": clean(title or ""),
                     "html": f"<html><body>{html}</body></html>"})
    locale = LOCALES.get(lang)
    if not locale:
        found = re.findall(r"jwpub://p/([A-Z]+):", "".join(d["html"] for d in docs))
        suffix = re.search(r"_([A-Z]+)\.jwpub$", path)
        locale = max(set(found), key=found.count) if found else suffix.group(1) if suffix else "E"
    return clean(pub.get("title") or symbol), docs, inner, locale

# ---------------------------------------------------------------- Links
def bible_ids(href):
    m = re.match(r"jwpub://b/\w+/(\d+):(\d+):(\d+)-(\d+):(\d+):(\d+)", href)
    if not m:
        return None
    b1, c1, v1, b2, c2, v2 = map(int, m.groups())
    a, z = f"{b1}{c1:03d}{v1:03d}", f"{b2}{c2:03d}{v2:03d}"
    return a if a == z else f"{a}-{z}"

def convert_href(href, mode, locale):
    if mode == "jwpub" or not href.startswith("jwpub://"):
        return href
    # jwlibrary:// no longer works with the current JW Library app (only on request)
    base = "jwlibrary:///finder?" if mode == "jwlibrary" else "https://www.jw.org/finder?"
    rng = bible_ids(href)
    if rng:
        return f"{base}wtlocale={locale}&bible={rng}"
    first = href[len("jwpub://"):].split("$")[0]
    mm = re.match(r"([pc])/([A-Z]+):(\d+)/?(.*)$", first)
    if not mm:
        return href
    kind, loc, docid, par = mm.groups()
    if kind == "c":      # study note: chapter:verse in the Bible book, not a paragraph
        book = int(docid) - 1001070104                 # 1001070144 = Matthew (40) etc.
        v = re.match(r"(\d+):(\d+)(?:-(\d+):(\d+))?$", par)
        if v and 1 <= book <= 66:
            c1, v1, c2, v2 = (int(x) if x else None for x in v.groups())
            rng = f"{book:02d}{c1:03d}{v1:03d}"
            if c2 is not None and (c2, v2) != (c1, v1):
                rng += f"-{book:02d}{c2:03d}{v2:03d}"
            return f"{base}wtlocale={loc}&bible={rng}&pub=nwtsty"
        par = ""
    out = f"{base}wtlocale={loc}&docid={docid}"
    nums = [int(x.split(":")[0]) for x in par.split("-") if x.split(":")[0].isdigit()] if par else []
    if nums:
        s, e = nums[0], nums[-1]
        out += f"&par={s}" if s == e else f"&par={s}-{e}"
    return out

# ---------------------------------------------------------------- Inline
def inline(node, mode, locale):
    out = []
    for ch in node.children:
        if isinstance(ch, NavigableString):
            out.append(str(ch))
        elif ch.name == "a":
            text = inline(ch, mode, locale)
            href = convert_href(ch.get("href", ""), mode, locale)
            m = re.match(r"^(\s*)(.*?)((?:[\s,;:.]|\s(?:und|and)\b)*)$", text, re.S)
            lead, core, trail = m.groups()
            out.append(f"{lead}[{core}]({href.replace(' ', '%20')}){trail}" if core.strip() else text)
        elif ch.name in ("em", "i"):
            t = inline(ch, mode, locale)
            out.append(f"*{t.strip()}*" if t.strip() else t)
        elif ch.name in ("strong", "b"):
            t = inline(ch, mode, locale)
            out.append(f"**{t.strip()}**" if t.strip() else t)
        else:
            out.append(inline(ch, mode, locale))
    return "".join(out)

def clean(s):
    s = s.replace("­", "").replace(" ", " ")
    s = re.sub(r"\*\*\s*\*\*", "", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"([)*])([,;])\[", r"\1\2 [", s)
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\s+\)", ")", s)
    s = re.sub(r"\s+([,;])", r"\1", s)
    s = re.sub(r"Abs\.?(\d)", r"Abs. \1", s)
    return s.strip()

def safe_filename(t):
    """Only letters, digits, spaces and . _ - (safe for Obsidian and desktops)."""
    t = re.sub(r"(\d):(\d)", r"\1.\2", t)          # 5:1 -> 5.1
    t = re.sub(r"\s*[–—]\s*", " - ", t)               # dash -> " - "
    t = t.replace("/", "-").replace(":", " -")
    t = re.sub(r"[^\w .\-]", "", t, flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip(" .-")

def yaml_str(t):
    return '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'

# ---------------------------------------------------------------- Read schedule
def is_schedule(soup):
    return any(h.get_text(strip=True) in WEEKDAYS for h in soup.find_all("h2"))

def parse_schedule(soup):
    days, cur, slot, end, h12 = [], None, None, 0, False
    meta = {"stand": "", "code": "", "title": clean(soup.find("h1").get_text(" ", strip=True)) if soup.find("h1") else ""}
    for el in soup.body.find_all(["h2", "p"]):
        cls = (el.get("class") or [""])[0]
        txt = clean(el.get_text(" ", strip=True))
        if el.name == "h2":
            cur = {"day": txt, "items": []}; days.append(cur); end = 0; continue
        if cur is None:
            continue
        if cls == "sn":
            if txt.startswith(("Pause", "Break")):
                dur = int((re.search(r"(\d+)", txt) or [0, 15])[1])
                cur["items"].append({"pause": dur})
            elif re.match(r"\d{1,2}:\d\d\s*[–-]\s*\d{1,2}:\d\d$", txt):
                slot = re.sub(r"\s*[–-]\s*", "–", txt)
                start, stop = map(mins, slot.split("–"))
                if start < end:                        # 12-hour clock: 1:00 after 12:00 is 13:00
                    start, h12 = start + 720, True
                if stop < start:
                    stop, h12 = stop + 720, True
                end = stop
        elif cls == "si":
            a = el.find("a")
            if a:
                extra = clean(el.get_text(" ", strip=True).replace(a.get_text(" ", strip=True), ""))
                cur["items"].append({"time": slot, "start": start, "end": stop, "title": clean(a.get_text(" ", strip=True)),
                                     "href": a.get("href", ""), "media": "(m)" in extra,
                                     "extra": extra.replace("(m)", "").strip(" ()"), "teacher": "", "code": ""})
            elif cur["items"] and "time" in cur["items"][-1]:
                m = re.match(r"(.*?)\s*(\d{5,})$", txt)
                cur["items"][-1]["teacher"] = m.group(1) if m else txt
                cur["items"][-1]["code"] = m.group(2) if m else ""
        elif cls == "sx":
            m = re.match(r"(\d\d/\d\d)\s+(\d+)", txt)
            if m:
                meta["stand"], meta["code"] = m.groups()
    meta["h12"] = h12
    return days, meta

# ---------------------------------------------------------------- Convert lesson
HEADS = ["h1", "h2", "h3", "h4", "h5", "h6"]
BLOCKS = HEADS + ["p", "li", "table", "img", "figcaption", "dt", "dd", "div"]
LEVEL = {"se": 0, "s5": 1, "sy": 1, "s6": 2, "s7": 3, "s8": 4, "s9": 5}

def table_lines(table, mode, locale):
    rows = []
    for tr in table.find_all("tr"):
        cells = []
        for td in tr.find_all(["td", "th"], recursive=False):
            parts = []
            for el in td.find_all(["p", "li"] + HEADS) or [td]:
                if el.name == "li" and el.find("p"):
                    continue
                t = clean(inline(el, mode, locale).replace("\n", " "))
                if t:
                    parts.append(("• " if el.name == "li" or el.find_parent("li") else "") + t)
            cells.append("<br>".join(parts).replace("|", "\\|"))
            cells += [""] * (int(td.get("colspan") or 1) - 1)
        if any(cells):
            rows.append(cells)
    if not rows:
        return []
    n = max(map(len, rows))
    rows = [r + [""] * (n - len(r)) for r in rows]
    if not table.find("th"):
        rows.insert(0, [""] * n)
    out = ["| " + " | ".join(r) + " |" for r in rows]
    return [""] + out[:1] + ["|" + " --- |" * n] + out[1:] + [""]

def convert_lesson(soup, mode, locale, labels, images=None):
    """images: list that collects image names (None = leave images out)."""
    stand = code = ""
    lines, stack, seen_h1, skipped = [], [], False, 0
    def para(*ls):
        stack.clear()
        lines.extend(["", *ls, ""])
    def bullet(level, t):
        # at most one level deeper than the previous item, otherwise it becomes a code block
        while stack and stack[-1] >= level:
            stack.pop()
        depth = len(stack)
        stack.append(level)
        if depth == 0 and lines and lines[-1] and not re.match(r"\s*(- |\d+\. )", lines[-1]):
            lines.append("")
        lines.append("    " * depth + (t if re.match(r"\d+\. ", t) else f"- {t}"))
    for el in soup.body.find_all(BLOCKS):
        if el.name != "table" and el.find_parent("table") or el.name == "table" and el.find_parent("table"):
            if el.name != "img":
                continue
        if el.name == "img":
            name = os.path.basename(el.get("src", "").split("://")[-1])
            if images is None or not name:
                skipped += 1
            else:
                images.append(name)
                para(f"![[{name}]]")
            continue
        if el.name == "table":
            stack.clear()
            lines += table_lines(el, mode, locale)
            continue
        if el.name in ("li", "div", "dt", "dd", "figcaption") and el.find(BLOCKS):
            continue                                   # content comes from the child elements
        if el.name == "h1" and not seen_h1:
            seen_h1 = True                             # is the note title
            continue
        cls = (el.get("class") or [""])[0]
        txt = clean(re.sub(r"\s*\n\s*", " ", inline(el, mode, locale)))
        if cls == "sx":
            m = re.match(r"(\d\d/\d\d)\s*\*?([^\W\d]\w*)?\*?\s*(\d+)", txt)
            if m:
                stand, code = m.group(1), f"{m.group(2) or ''} {m.group(3)}".strip()
            elif txt:
                para(txt)
            continue
        if not txt:
            continue
        if el.name in HEADS:
            plain = txt.replace("**", "")
            m = re.match(r"(.+?):\s*(\w+)$", plain)     # e.g. "Study Guide: None"
            head, rest = (m.group(1), m.group(2)) if m else (plain.rstrip(":"), "")
            para(f"{'#' * max(2, int(el.name[1]))} {head.strip()}")
            if rest:
                lines.append(f"*{rest.strip().capitalize()}*")
        elif re.match(r"(Quellen|Sources?|References?):", txt):
            body = txt.split(":", 1)[1].strip()
            if body.lower().strip(".") not in ("keine", "none", ""):
                para(f"> [!info] {labels['sources']}", f"> {body}")
        elif re.match(r"\*\*(Hinweis|Note)[^*]*:\*\*", txt):
            head, body = re.match(r"\*\*([^*]*):\*\*\s*(.*)$", txt, re.S).groups()
            para(f"> [!note] {head}", f"> {body}")
        elif el.find_parent("li") or el.name == "li":
            bullet(len(el.find_parents("li")) + (el.name == "li") - 1, txt)
        elif cls in LEVEL:
            bullet(LEVEL[cls], txt.lstrip("• ").strip())
        elif cls in ("contextTtl", "themeScrp") and "*" not in txt.strip("*"):
            para(f"*{txt.strip('*')}*")
        else:
            para(txt)
    body = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    body = re.sub(r"(?<!!)\[\[", r"\\[[", body)          # "[" before a link is not a wikilink
    return body, stand, code, skipped

# ---------------------------------------------------------------- Write schedule
def mins(t):
    h, m = t.split(":"); return int(h) * 60 + int(m)

def fmt(m, h12):
    h = m // 60
    return f"{h - 12 if h12 and h > 12 else h}:{m % 60:02d}"

def segments(items, labels, h12):
    """Split a day into blocks; separator = break or gap >= 30 min."""
    segs, seps, cur, end = [], [], [], None
    for it in items:
        if "pause" in it:
            if cur:
                segs.append(cur); cur = []
                seps.append((labels["break"], f"{fmt(end, h12)}–{fmt(end + it['pause'], h12)}"))
                end += it["pause"]
            continue
        s, e = it["start"], it["end"]
        if cur and end is not None and s - end >= 30:
            segs.append(cur); cur = []
            seps.append((labels["lunch"], f"{fmt(end, h12)}–{fmt(s, h12)}"))
        cur.append(it); end = e
    if cur:
        segs.append(cur)
    return segs, seps

def schedule_table(days, link_of, labels_of, h12):
    split = {d["day"]: segments(d["items"], labels_of, h12) for d in days}
    ref = max(split.values(), key=lambda x: len(x[0]))
    n = len(ref[0])
    roman = ["I", "II", "III", "IV"]
    labels, count = [], {labels_of["morning"]: 0, labels_of["afternoon"]: 0}
    for seg in ref[0]:
        part = labels_of["morning" if seg[0]["start"] < 12 * 60 else "afternoon"]
        labels.append(part)
    tot = {p: labels.count(p) for p in set(labels)}
    named = []
    for p in labels:
        count[p] += 1
        named.append(p if tot[p] == 1 else f"{p} {roman[count[p] - 1]}")
    rows = []
    for i in range(n):
        cells = []
        for d in days:
            segs = split[d["day"]][0]
            cell = []
            for it in (segs[i] if i < len(segs) else []):
                parts = [f"**{it['time']}**", link_of(it) + (" (m)" if it["media"] else "")]
                if it["extra"]:
                    parts.append(f"*{it['extra']}*")
                parts.append(f"[JW Library]({it['href']})")
                if it["teacher"]:
                    parts.append(it["teacher"])
                cell.append("<br>".join(parts))
            cells.append("<br><br>".join(cell))
        rows.append(f"| **{named[i]}** | " + " | ".join(cells) + " |")
        if i < n - 1:
            kind = ref[1][i][0]
            sep = []
            for d in days:
                seps = split[d["day"]][1]
                sep.append(f"*{seps[i][1]}*" if i < len(seps) else "")
            rows.append(f"| **{kind}** | " + " | ".join(sep) + " |")
    head = ["| | " + " | ".join(d["day"] for d in days) + " |", "| --- |" + " --- |" * len(days)]
    return head + rows

# ---------------------------------------------------------------- Main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", metavar="FILE.jwpub")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lang", default="auto", choices=["auto", "de", "en"], help="language of generated labels")
    ap.add_argument("--links", default="jworg", choices=["jworg", "jwpub", "jwlibrary"])
    ap.add_argument("--titles")
    ap.add_argument("--folder-name")
    ap.add_argument("--tags", default="")
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--images", action="store_true", help="copy images from the .jwpub and embed them")
    ap.add_argument("--overwrite", action="store_true", help="replace an existing output folder")
    a = ap.parse_args()
    mode = a.links
    wrong = [p for p in a.files if not p.lower().endswith(".jwpub")]
    if wrong:
        sys.exit(f"ERROR: Only .jwpub files are supported, not: {', '.join(wrong)}")
    titles_override = {int(k): v for k, v in json.load(open(a.titles, encoding="utf-8")).items()} if a.titles else {}

    docs, schedule, pub_title, media = [], None, "", {}
    lang = None if a.lang == "auto" else a.lang
    for p in a.files:
        title, entries, inner, locale = read_jwpub(p)
        lang = lang or ("de" if locale == "X" else "en")
        pub_title = pub_title or title
        media.update({os.path.basename(n): (inner, n) for n in inner.namelist()})
        for d in entries:
            soup = BeautifulSoup(d["html"], "html.parser")
            if is_schedule(soup) and schedule is None:
                schedule, schedule_locale = soup, locale
            else:
                docs.append((soup, d["docid"], d["title"], locale))
    if not docs:
        sys.exit("ERROR: No documents found in the publication.")
    L = LABELS[lang]
    lessons, skipped_images, used_images = [], 0, []
    # If every title has its own number (possibly with gaps), use that number
    own = [re.match(r"(\d+)\. ", d[2]) for d in docs]
    own = [int(m.group(1)) for m in own] if all(own) else []
    numbers = own if len(set(own)) == len(docs) else list(range(1, len(docs) + 1))
    for idx, (soup, docid, title, locale) in zip(numbers, docs):
        body, stand, code, skipped = convert_lesson(soup, mode, locale, L, used_images if a.images else None)
        skipped_images += skipped
        h1 = soup.find("h1")
        raw = clean(h1.get_text(" ", strip=True)) if h1 else f"{L['document']} {docid}"
        if title.startswith(f"{idx}. "):
            title = title.split(". ", 1)[1]            # number is already in the file name
        lessons.append({"n": idx, "raw": title or raw, "body": body, "stand": stand, "code": code,
                        "docid": docid, "title": titles_override.get(idx), "day": None})

    days, smeta = (parse_schedule(schedule) if schedule else ([], {}))
    for d in days:
        for it in d["items"]:
            if "href" in it:
                m = re.match(r"jwpub://p/[A-Z]+:(\d+)", it["href"])
                it["docid"] = m.group(1) if m else None
                it["href"] = convert_href(it["href"], mode, schedule_locale)
    # match lessons to schedule entries (by document ID)
    entries = [it for d in days for it in d["items"] if "time" in it]
    for d in days:
        for it in d["items"]:
            if "time" in it:
                it["day"] = d["day"]
    by_docid = {l["docid"]: l for l in lessons }
    for it in entries:
        l = by_docid.get(it.get("docid"))
        if l is None:
            continue
        it["lesson"] = l
        l["day"] = it["day"]
        if not l["title"]:
            l["title"] = it["title"]
    for l in lessons:
        if not l["title"]:
            l["title"] = l["raw"]  # fallback: original heading (fix with --titles if needed)
        l["file"] = f"{l['n']:0{max(2, len(str(max(numbers))))}d} {safe_filename(l['title'])}"

    # links within the publication -> wikilinks (school material is not on jw.org)
    if mode != "jwpub":
        def internal(m):
            l = by_docid.get(m.group(2))
            text = re.sub(r"[*\[\]|]", "", m.group(1)).strip()
            sep = "\\|" if m.string[m.string.rfind("\n", 0, m.start()) + 1:].startswith("| ") else "|"
            return f"[[{l['file']}{sep}{text}]]" if l else m.group(0)
        for l in lessons:
            l["body"] = re.sub(r"\[([^\[\]]*)\]\([^()\s]*finder\?wtlocale=[A-Z]+&docid=(\d+)[^()\s]*\)", internal, l["body"])

    guess = smeta.get("title", "").split("–")[0].strip() if schedule else ""
    folder = a.folder_name or (safe_filename(guess) if guess and not guess.isupper() else "") or safe_filename(pub_title) or L["notes"]
    root = os.path.join(a.out, folder)
    if os.path.exists(root):
        if not a.overwrite:
            sys.exit(f"ERROR: {root} already exists. --overwrite replaces the whole folder.")
        shutil.rmtree(root)
    os.makedirs(root)
    tags = [t for t in ["jw"] + [x.strip() for x in a.tags.split(",") if x.strip()]]
    day_dir = {d["day"]: f"{i:02d}-{d['day']}" for i, d in enumerate(days, 1)}
    sched_name = f"00 {L['schedule']}"

    for l in lessons:
        sub = day_dir.get(l["day"], "")
        os.makedirs(os.path.join(root, sub), exist_ok=True)
        fm = ["---", f"title: {yaml_str(l['title'])}", f"{L['lesson']}: {l['n']}"]
        if l["stand"]:
            fm.append(L["edition"] + f': "{l["stand"]}"')
        if l["code"]:
            fm.append(f'code: "{l["code"]}"')
        if l["day"]:
            fm.append(f"{L['day']}: {l['day']}")
        fm += ["tags:"] + [f"  - {t}" for t in tags] + ["---", ""]
        back = f"← [[{sched_name}|{L['back']}]]\n\n" if schedule else ""
        md = "\n".join(fm) + f"# {l['title']}\n\n{back}{l['body']}\n"
        open(os.path.join(root, sub, l["file"] + ".md"), "w", encoding="utf-8").write(md)

    if schedule:
        def link_of(it):
            l = it.get("lesson")
            return f"[[{l['file']}\\|{l['title']}]]" if l else it["title"]
        table = schedule_table(days, link_of, L, smeta["h12"])
        st = smeta.get("title") or L["schedule"]
        st = st if not st.isupper() else f"{folder} – {L['schedule']}"
        fm = ["---", f"title: {yaml_str(st)}"]
        if smeta.get("stand"):
            fm.append(L["edition"] + f': "{smeta["stand"]}"')
        if smeta.get("code"):
            fm.append(f'code: "{smeta["code"]}"')
        fm += ["tags:"] + [f"  - {t}" for t in tags + [L["schedule"].lower()]] + ["---", ""]
        md = fm + [f"# {st}", ""] + table + ["", f"> [!info] {L['legend']}", f"> (m) = {L['media']}", ""]
        open(os.path.join(root, sched_name + ".md"), "w", encoding="utf-8").write("\n".join(md))
    else:
        idx = ["---", f"title: {yaml_str(folder)}", "tags:"] + [f"  - {t}" for t in tags] + ["---", "", f"# {folder}", ""]
        idx += [f"{l['n']}. [[{l['file']}|{l['title']}]]" for l in lessons]
        open(os.path.join(root, f"00 {L['overview']}.md"), "w", encoding="utf-8").write("\n".join(idx) + "\n")

    missing = []
    for name in dict.fromkeys(used_images):
        if name not in media:
            missing.append(name)
            continue
        os.makedirs(os.path.join(root, L["media"]), exist_ok=True)
        z, member = media[name]
        with open(os.path.join(root, L["media"], name), "wb") as fh:
            fh.write(z.read(member))

    # check: every wikilink resolves
    names = {f[:-3] for _, _, fs in os.walk(root) for f in fs if f.endswith(".md")}
    names |= {f for _, _, fs in os.walk(root) for f in fs if not f.endswith(".md")}
    broken = []
    for dp, _, fs in os.walk(root):
        for f in (x for x in fs if x.endswith(".md")):
            for target in re.findall(r"(?<!\\)\[\[([^\]\\|#]+)", open(os.path.join(dp, f), encoding="utf-8").read()):
                if target not in names:
                    broken.append((f, target))
    leftover = sum(open(os.path.join(dp, f), encoding="utf-8").read().count("jwpub://")
                   for dp, _, fs in os.walk(root) for f in fs if f.endswith(".md")) if mode != "jwpub" else 0
    print(f"Folder: {root}")
    print(f"Lessons: {len(lessons)} | Schedule: {'yes' if schedule else 'no'} | Links: {mode} | Language: {lang}")
    print(f"Broken wikilinks: {broken or 'none'} | Remaining jwpub links: {leftover}")
    if skipped_images:
        print(f"NOTE: {skipped_images} images not copied" + ("." if a.images else " - use --images to include them."))
    if missing:
        print(f"NOTE: Images missing from the publication: {missing}")
    upper = [l["n"] for l in lessons if l["title"].isupper()]
    if upper:
        print(f"NOTE: Titles in ALL CAPS for lesson {upper} - fix with --titles.")
    if a.zip:
        z = shutil.make_archive(os.path.join(a.out, safe_filename(folder) + " Obsidian"), "zip", a.out, folder)
        print(f"ZIP: {z}")

if __name__ == "__main__":
    main()
