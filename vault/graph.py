"""Connect, colour and query a folder of Markdown notes (an Obsidian vault). Python only, no server. Search is by words. (It can also use a meaning.py beside it, which is not included here.)
Files are the truth. A SQLite index in ~/.cache/vault-graph (GRAPH_CACHE to move it) is a copy: each run stats every file and
re-reads only those whose size or time changed, so a query costs a folder walk. Delete the cache at any time; the next run rebuilds it.

graph.py sync [--dry]     link every unconnected file from its folder's index note, link notes that name each other, colour the graph, and draw Map.canvas for Obsidian: every file boxed by folder,
                          with a line between files in different folders that name or link each other (none for a nested Git repo). Leaves the map alone once its first card has another title
graph.py find WORDS       the best passages in full (a note's section, a PDF's page), each with file, place and date, then other files that match. Any word counts,
                          endings don't matter: add words the document itself would use. PDFs in a PRIVATE folder are found by name only
                          a word the vault never uses is also searched by its closest spelling. A question that asks what connects two names, or for everything on one, gets `about`
graph.py about NAME [+ NAME]  every file that writes the name, the names written beside it more than usual, and its passages; with two names, what holds both, else the names that sit beside each
graph.py eval FILE [--plain]  share of questions in FILE ([{q, ask: words to search, must: [regex, ..], none}]) whose answer is in what find prints (--plain asks q as typed, not `ask`); run it before and after changing find
graph.py links NOTE       what a note links to, and what links to it
graph.py orphans          files with no path to the home note
graph.py sql "SELECT .."  read only, since the files are the truth. Tables: notes(path, title, folder, ext, size, modified), links(src, dst), parts(path, title, place, body)
--vault DIR               the folder to search (default: three folders above this file, so pass it). Any folder works; only sync and orphans need a home note

Folders never to open: one name per line in VAULT/.graph-skip, any case. Every copy of this script obeys it, and text already indexed from them is wiped on the next run.
An index note has its folder's name (Work/Work.md). A file with no index note beside it goes to the nearest one above, then to Home.md.
An iCloud file not downloaded (.Name.md.icloud) counts by name and is never edited.
redact.py, kept beside this file, hides most card, account and ID numbers and passwords in what is printed; it can miss an unusual format.
Never: change text outside its own block, edit notes inside a nested Git repo (index notes excepted), open a SKIP folder, delete a file."""
import difflib, hashlib, json, math, os, re, shutil, sqlite3, subprocess, sys, tempfile, unicodedata
from urllib.parse import quote, unquote
from datetime import datetime
from redact import clean
try: import meaning
except ImportError: meaning = None

HOME = "Home.md"
MAP, CARD, GAP = "Map.canvas", (260, 80), 20
HIDE = f"-path:/^{re.escape(MAP)}$/"
MAPNOTE = "# Map\nEvery note and document the search covers (not Home or skipped folders), boxed by its folder, the most connected first. A line joins files in different folders when one names or links the other (code folders get no lines). Click a title to open it. Redrawn on every sync: to keep your own version, change this title."
SKIP = {"private", "node_modules", "__pycache__"}
SKIPFILE = ".graph-skip"
DOCS = {".md", ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".csv", ".canvas", ".base"}
PRIVATE = re.compile(r"(^|/)(Confidential)/")
CACHE = os.environ.get("GRAPH_CACHE") or os.path.expanduser("~/.cache/vault-graph")
START, END = "%% auto-links:start %%", "%% auto-links:end %%"
BLOCK = re.compile(rf"^{START}[ \t]*\r?\n(?:.*\n)*?{END}[ \t]*\r?$", re.M)
MARKER = re.compile(rf"^(?:{START}|{END})[ \t]*\r?$", re.M)
WIKI = re.compile(r"\[\[([^\]|#^]+)[^\]]*\]\]")
MDLINK = re.compile(r"\]\((?!\w+:)<?([^)>#]+)")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
STOP = set("a about am an and any are as at be been by can could did do does for from get give got had has have how i if in into is it its just long many may me much my of off on or our out should so than that the their them then there these they this to up us was we were what when where which who whom whose why will with would you your".split())
PDFKIT = "ObjC.import('PDFKit'); function run(a) { const d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0])); if (d.isNil() || !d.pageCount) throw new Error('unreadable PDF'); const t = []; for (let i = 0; i < d.pageCount; i++) t.push(ObjC.unwrap(d.pageAtIndex(i).string) || ''); return t.join('\\f') }"
POPPLER = shutil.which("pdftotext", path=os.environ.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin")
PART, PER_FILE, ROOM = 1000, 3, 4500
NAME = re.compile(r"[A-Z][\w&'’-]*(?: (?:of |de |& )?[A-Z][\w&'’-]*){1,3}|\b[A-Z]{3,}\b")
TIE = r"(?:connect(?:s|ed|ions?)?|link(?:s|ed)?|related|relation(?:ship)?s?|tied|ties?)"
PAIR = re.compile(rf"\b{TIE}\b(?: (?:is|are|there|between))* (?!to |with )(.+?) (?:and|to|with) (.+)|^(?:how )?(?:is|are) (.+?) {TIE} (?:to|with) (.+)", re.I)
WHOLE = re.compile(r"\b(?:everything|every (?:file|note|mention)|all (?:files|notes|mentions))\b.*? (?:about|on|of|from|with|mentions?|names?|for) (.+)", re.I)
PALETTE = [0x4CC9F0, 0xF72585, 0x80ED99, 0xFFB703, 0x9B5DE5, 0xFB8500, 0x2EC4B6, 0xEF476F, 0x8ECAE6, 0xB5E48C]
SCHEMA = ("CREATE TABLE IF NOT EXISTS notes(path PRIMARY KEY,title,folder,ext,size,modified,stamp);CREATE TABLE IF NOT EXISTS links(src,dst);CREATE INDEX IF NOT EXISTS links_src ON links(src);"
          "CREATE INDEX IF NOT EXISTS links_dst ON links(dst);CREATE TABLE IF NOT EXISTS texts(path PRIMARY KEY,raw);"
          "CREATE VIRTUAL TABLE IF NOT EXISTS parts USING fts5(path,title,place,body,tokenize='porter unicode61')")
ORPHANS = "WITH RECURSIVE seen(p) AS (SELECT path FROM notes WHERE path=? UNION SELECT dst FROM links JOIN seen ON src=p UNION SELECT src FROM links JOIN seen ON dst=p) SELECT path FROM notes WHERE path NOT IN seen ORDER BY path"
EXCLUDE = r'-path:"/private/" -path:"__pycache__" -path:/\.(py|pyc|js|ts|sh|html|css|json|jsonl|toml|ya?ml|plist)$/'


def key(s): return unicodedata.normalize("NFC", s).lower()


def title(path): return os.path.splitext(os.path.basename(path))[0] if path.endswith(".md") else os.path.basename(path)


def broken(text):
    marks, block = len(MARKER.findall(text)), BLOCK.search(text)
    return marks > 0 and (marks != 2 or not block or any(c.start() < block.end() and c.end() > block.start() for c in CODE.finditer(text)))


def strip_block(text): return text if broken(text) else BLOCK.sub("", text)


def place(text, body):
    m = BLOCK.search(text); nl = "\r\n" if "\r\n" in text else "\n"; block = nl.join([START, *body, END])
    if m and body: return text[:m.start()] + block + text[m.end():]
    if m: return re.sub(r"\r?\n\Z", "", text[:m.start()]) + re.sub(r"\A\r?\n", "", text[m.end():])
    return text + ("" if not text or text.endswith("\n") else nl) + nl + block + nl if body else text


def scan(vault):
    found, repos = {}, []; skip = {d.lower() for d in SKIP}
    if os.path.exists(f"{vault}/{SKIPFILE}"):
        with open(f"{vault}/{SKIPFILE}", encoding="utf-8-sig") as f: skip |= {line.strip().strip("/").lower() for line in f if line.strip()}
    for base, dirs, names in os.walk(vault):
        rel = os.path.relpath(base, vault).replace(os.sep, "/"); rel = "" if rel == "." else rel + "/"
        if rel and os.path.exists(base + "/.git"): repos.append(rel)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d.lower() not in skip and (rel + d).lower() not in skip)
        for n in sorted(names):
            p = os.path.join(base, n); n = n[1:-7] if n.startswith(".") and n.endswith(".icloud") else n
            if n.startswith(".") or os.path.splitext(n)[1].lower() not in DOCS or os.path.islink(p) or rel + n == MAP: continue
            s = os.stat(p); found[rel + n] = (f"{s.st_mtime_ns}:{s.st_size}", p, s)
    return found, repos


def pdf_text(path):
    text = None
    for cmd in [[POPPLER, "-layout", path, "-"]] * bool(POPPLER) + [["osascript", "-l", "JavaScript", "-e", PDFKIT, path]] * (sys.platform == "darwin"):
        try: out = subprocess.run(cmd, capture_output=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired): continue
        if out.returncode == 0: text = out.stdout.decode("utf-8", "ignore").strip(" \n") if out.stdout.strip() else ""
        if text: break
    return text


def read(path):
    if path.endswith(".pdf"): return "", "" if PRIVATE.search(path) else pdf_text(path)
    try:
        with open(path, encoding="utf-8", newline="") as f: t = f.read()
        return t, strip_block(t)
    except (UnicodeDecodeError, OSError): return None, ""


def pieces(text):
    held = ""
    for line in text.splitlines():
        line = re.sub(r"\s{3,}", " | ", line.strip())
        for bit in [line[i:i + PART] for i in range(0, len(line), PART)]:
            if held and len(held) + len(bit) > PART: yield held; held = ""
            held += bit + "\n"
    if held.strip(): yield held


def passages(path, body):
    if path.endswith(".pdf"): sections = [(f"p. {n}", t) for n, t in enumerate(body.split("\f"), 1)]
    else:
        cuts = [0, *(m.start() for m in re.finditer(r"^#{1,6} ", body, re.M)), len(body)]
        sections = [(m[1].strip() if (m := re.match(r"#+ (.*)", body[a:b])) else "", body[a:b]) for a, b in zip(cuts, cuts[1:])]
    return [(place, piece) for place, t in sections for piece in pieces(t)] or [("", "")]


def writable():
    """Use the cache folder, or one in the temp folder where a sandbox keeps the home folder read-only."""
    global CACHE
    for folder in (CACHE, os.path.join(tempfile.gettempdir(), f"vault-graph-{getattr(os, 'getuid', lambda: 'me')()}")):
        try:
            os.makedirs(folder, 0o700, exist_ok=True); os.chmod(folder, 0o700)
            with tempfile.TemporaryFile(dir=folder): CACHE = folder; return
        except OSError as e: why = e
    sys.exit(f"graph.py: no writable folder for the index ({why}). Set GRAPH_CACHE to one.")


def load(vault, linked=False):
    if not os.path.isdir(vault): sys.exit(f"graph.py: no folder at {vault}. Pass --vault DIR.")
    top = os.path.realpath(vault)
    while (top := os.path.dirname(up := top)) != up:
        if os.path.exists(f"{top}/{SKIPFILE}"): sys.exit(f"graph.py: {vault} is inside {top}, which has its own {SKIPFILE}. Pass --vault \"{top}\" so its private folders stay closed.")
    if linked and not os.path.exists(f"{vault}/{HOME}"): sys.exit(f"graph.py: {vault} is not the vault (no {HOME}). Pass --vault DIR, or set HOME at the top of this file to your main note.")
    found, repos = scan(vault); writable(); each = "IN (SELECT value FROM json_each(?))"
    key = vault + SCHEMA + open(__file__, encoding="utf-8").read(); path = f"{CACHE}/{hashlib.sha1(key.encode()).hexdigest()[:16]}.db"
    os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600)); os.chmod(path, 0o600)
    db = sqlite3.connect(path, timeout=60); db.execute("PRAGMA secure_delete=ON"); db.executescript(SCHEMA); db.execute("INSERT INTO parts(parts, rank) VALUES('secure-delete', 1)") if sqlite3.sqlite_version_info >= (3, 42) else None
    old = dict(db.execute("SELECT path, stamp FROM notes")); new = [p for p, f in found.items() if old.get(p) != f[0]]; same = set(old) == set(found)
    texts = {p: read(found[p][1]) if found[p][1].endswith((".md", ".pdf")) else (None if p.endswith(".md") else "", "") for p in new}
    with db:
        gone = json.dumps(new + [p for p in old if p not in found]); db.execute(f"DELETE FROM notes WHERE path {each}", (gone,)); db.execute(f"DELETE FROM texts WHERE path {each}", (gone,)); db.execute(f"DELETE FROM parts WHERE path {each}", (gone,))
        db.execute(f"DELETE FROM links WHERE src {each}", (gone,)) if same else db.execute("DELETE FROM links")
        for p in new:
            stamp, _, s = found[p]; raw, body = texts[p]
            db.execute("INSERT INTO notes VALUES(?,?,?,?,?,?,?)", (p, title(p), os.path.dirname(p), os.path.splitext(p)[1][1:].lower(), s.st_size, datetime.fromtimestamp(s.st_mtime).strftime("%Y-%m-%d %H:%M"), "retry" if body is None else stamp))
            db.execute("INSERT INTO texts VALUES(?,?)", (p, raw)); db.executemany("INSERT INTO parts VALUES(?,?,?,?)", [(p, title(p), place, piece) for place, piece in passages(p, body or "")])
        if new or not same:
            names = Names(found); redo = json.dumps(new if same else list(found))
            db.executemany("INSERT INTO links VALUES(?,?)", [(p, d) for p, t in db.execute(f"SELECT path, raw FROM texts WHERE path {each}", (redo,)).fetchall() for d in sorted(outgoing(t or "", p, names))])
    return db, repos


class Names:
    def __init__(self, files):
        self.by = {}
        for p in files: self.by.setdefault(key(os.path.basename(p)), []).append(p)

    def resolve(self, target, src):
        t = key(target.strip().rstrip("\\").replace("\\", "/"))
        for want in (t, t + ".md"):
            near = os.path.normpath(os.path.join(key(os.path.dirname(src)), want)).replace(os.sep, "/")
            hits = [p for p in self.by.get(want.rsplit("/", 1)[-1], []) if key(p) in (want, near) or ("/" + key(p)).endswith("/" + want)]
            if hits: return min(hits, key=lambda p: (key(p) != want, key(p) != near, p.count("/"), p))
        return None

    def link(self, p):
        label = re.sub(r"[\[\]]", " ", title(p))
        if re.search(r"[#^|\[\]]", p): return f"[{label}]({quote(p)})"
        if len(self.by[key(os.path.basename(p))]) == 1: return f"[[{title(p)}]]"
        return f"[[{p[:-3] if p.endswith('.md') else p}|{'/'.join(p.split('/')[-2:])}]]"


def outgoing(text, src, names):
    text = CODE.sub(" ", text)
    return {d for t in WIKI.findall(text) + [unquote(u) for u in MDLINK.findall(text)] if (d := names.resolve(t, src)) and d != src}


def is_index(p): return p == HOME or p.count("/") and os.path.basename(p)[:-3] == p.split("/")[-2]


def hub(p, files, stuck):
    parts = p.split("/")[:-1]
    while parts:
        h = "/".join(parts + [parts[-1] + ".md"])
        if h in files and h != p and h not in stuck: return h
        parts.pop()
    return HOME if p != HOME and HOME not in stuck else None


def neighbours(files, links):
    near = {p: set() for p in files}
    for s, ds in links.items():
        for d in ds: near[s].add(d); near[d].add(s)
    return near


def spread(near, seen, start):
    todo = [start]; seen.add(start)
    while todo:
        for n in near[todo.pop()] - seen: seen.add(n); todo.append(n)


def reached(files, links):
    seen = set()
    if HOME in files: spread(neighbours(files, links), seen, HOME)
    return seen


def mentions(files, links, names, locked):
    heads = {}
    for p in files:
        t = title(p); first = re.match(r"\w+", t)
        if p.endswith(".md") and first and len(names.by[key(os.path.basename(p))]) == 1 and (" " in t or re.fullmatch(r"[A-Z]{3,}", t)): heads.setdefault(first[0], []).append((t, p))
    out = {}
    for p, text in files.items():
        if not p.endswith(".md") or locked(p): continue
        plain = re.sub(r"https?://\S+", " ", MDLINK.sub(" ", WIKI.sub(" ", CODE.sub(" ", text))))
        found = {d for w in re.finditer(r"\w+", plain) for t, d in heads.get(w[0], ())
                 if plain.startswith(t, w.start()) and not re.match(r"[\w/-]", plain[w.start() + len(t):w.start() + len(t) + 1]) and not re.match(r"[\w/.-]", plain[max(0, w.start() - 1):w.start()])
                 and d != p and d not in links[p] and p not in links[d]}
        if found: out[p] = found
    return out


def plan(files, repos, unread=frozenset()):
    stuck = unread | {p for p, t in files.items() if broken(t)}
    clean = {p: strip_block(t) for p, t in files.items()}; names = Names(files)
    links = {p: outgoing(t, p, names) for p, t in clean.items()}
    locked = lambda p: p in stuck or any(p.startswith(r) for r in repos) and not is_index(p)
    related = mentions(clean, links, names, locked); filed = {}
    for p, ds in related.items(): links[p] = links[p] | ds
    near, seen = neighbours(files, links), set(); spread(near, seen, HOME)
    for p in sorted(files, key=lambda p: (p.count("/"), not is_index(p), p)):
        if p in seen or not (h := hub(p, files, stuck)): continue
        filed.setdefault(h, set()).add(p); links[h] = links[h] | {p}; near[h].add(p); near[p].add(h)
        if h in seen: spread(near, seen, p)
    new = {}
    for p in files:
        if not p.endswith(".md") or p in stuck: continue
        body = [f"- {names.link(d)}" for d in sorted(filed.get(p, ()))]
        if related.get(p): body += [""] * bool(body) + ["Related: " + " · ".join(names.link(d) for d in sorted(related[p]))]
        want = place(files[p], body)
        if want != files[p]: new[p] = want
    return new, links


def write(path, text, expect=None):
    if expect is not None:
        with open(path, encoding="utf-8", newline="") as f:
            if f.read() != expect: return False
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".graph-")
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f: f.write(text)
    if os.path.exists(path): os.chmod(tmp, os.stat(path).st_mode & 0o777)
    os.replace(tmp, path); return True


def colours(vault, settings):
    seen = settings.get("search") or EXCLUDE; seen += "" if HIDE in seen else f" {HIDE}"
    tops = sorted(d for d in os.listdir(vault) if os.path.isdir(f"{vault}/{d}") and not d.startswith("."))
    groups = settings.get("colorGroups", []); used = {g["color"]["rgb"] for g in groups}; spare = [c for c in PALETTE if c not in used]; ours = []
    for i, t in enumerate(tops):
        q = "path:/^" + re.escape(t).replace("\\ ", " ") + "\\//"; old = [g for g in groups if g["query"] in (q, f"path:{t}", f'path:"{t}"')]
        groups = [g for g in groups if g not in old]
        ours.append({"query": q, "color": old[0]["color"] if old else {"a": 1, "rgb": spare.pop(0) if spare else PALETTE[i % len(PALETTE)]}})
    old = [g for g in groups if g["query"] == "file:" + HOME[:-3]]; groups = [g for g in groups if g not in old]
    home = {"query": "path:/^" + re.escape(HOME) + "$/", "color": {"a": 1, "rgb": 0xFFD166}}
    if not any(g["query"] == home["query"] for g in groups): groups.insert(0, home)
    return {**settings, "colorGroups": groups + ours, "search": seen, "showAttachments": True, "showOrphans": False}


def sync(vault, dry):
    db, repos = load(vault, linked=True); rows = db.execute("SELECT path, raw FROM texts").fetchall(); files = {p: t or "" for p, t in rows}; unread = {p for p, t in rows if t is None}
    before = len(files) - len(db.execute(ORPHANS, (HOME,)).fetchall()); new, links = plan(files, repos, unread)
    done = [p for p, t in new.items() if dry or write(f"{vault}/{p}", t, files[p])]
    g = f"{vault}/.obsidian/graph.json"; painted = False
    if os.path.isdir(os.path.dirname(g)):
        old = json.load(open(g, encoding="utf-8")) if os.path.exists(g) else {}; want = colours(vault, old); painted = want != old
        if painted and not dry: write(g, json.dumps(want, indent=2))
    print(json.dumps({"files": len(files), "connected_before": before, "connected": len(reached(files, links)), "notes_changed": done, "broken_markers": [p for p, t in files.items() if broken(t)], "unreadable": sorted(unread), "pdfs_without_text": [p for p, in db.execute("SELECT path FROM parts WHERE path LIKE '%.pdf' AND body = '' ORDER BY path") if not PRIVATE.search(p)], "skipped_changed_meanwhile": sorted(set(new) - set(done)), "colours_changed": painted, "map": None if dry else draw(*load(vault), vault), "meaning": None if dry else learned(vault), "dry": dry}, ensure_ascii=False))


def plain(s): return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def phrase(name): return '"' + " ".join(re.findall(r"\w+", name)) + '"'


def named(db, name):
    words = re.findall(r"\w+", plain(name))
    if not words: return []
    exact = re.compile(r"(?<![^\W_])" + r"[\W_]+".join(map(re.escape, words)) + r"(?![^\W_])", re.I)
    rows = db.execute("SELECT parts.rowid, parts.path, place, body, modified FROM parts JOIN notes ON notes.path = parts.path WHERE parts MATCH ? ORDER BY bm25(parts,1,4,3,1)", (phrase(name),))
    return [r for r in rows if exact.search(plain(f"{r[1]}\n{r[2]}\n{r[3]}"))]


def names_in(text):
    out = set()
    for m in NAME.findall(text):
        words = [re.sub(r"['’]s?$", "", w) for w in m.split(" ")]
        while words and words[0].lower() in STOP: words.pop(0)
        if len(words) > 1 or words and re.fullmatch(r"[A-Z]{3,}", words[0]): out.add(" ".join(words))
    return out


def beside(db, rows, name):
    own, seen = set(re.findall(r"\w+", plain(name).lower())), {}
    for r in rows:
        for n in names_in(r[3]):
            if not own & set(re.findall(r"\w+", plain(n).lower())): seen.setdefault(n, []).append(r)
    total, best = db.execute("SELECT count(*) FROM parts").fetchone()[0], []
    for n, hits in sorted(seen.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:60]:
        lift = len(hits) / len(rows) * total / max(1, db.execute("SELECT count(*) FROM parts WHERE parts MATCH ?", (phrase(n),)).fetchone()[0])
        if lift > 1.5: best.append((len(hits) * math.log2(lift), n, hits, lift))
    return sorted(best, key=lambda b: (-b[0], b[1]))


def show(rows, room=ROOM):
    out, seen, used = [], set(), {}
    for _, path, place, body, modified in rows:
        if not body.strip() or body in seen or used.get(path, 0) >= PER_FILE or len(body) > room: continue
        seen.add(body); used[path] = used.get(path, 0) + 1; room -= len(body); out.append(f"## {path}{' · ' * bool(place)}{place} ({modified[:10]})\n{body.strip()}\n")
    return "\n".join(out)


def files_of(rows):
    by = {}
    for r in rows: by.setdefault((r[1], r[4][:10]), []).append(r)
    return "\n".join(f"- {p} ({day}) ×{len(rs)}" for (p, day), rs in sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0])))


def about(db, names):
    names = [n.strip(" ?.!\"“”") for n in names]; found = [named(db, n) for n in names]
    if not all(found): return ""
    if len(names) == 1:
        rows = found[0]; near = " · ".join(f"{n} ({len(hits)}, {lift:.0f}× usual)" for _, n, hits, lift in beside(db, rows, names[0])[:12])
        return f"Read as: every file that writes “{names[0]}”. {len({r[1] for r in rows})} files, {len(rows)} passages.\n{files_of(rows)}\n\nWritten beside it more than usual: {near or 'nothing'}\n\n{show(rows, 3000)}"
    (a, b), (ra, rb) = names, found; ids, paths = {r[0] for r in rb}, {r[1] for r in rb}; note = "Being written together is a lead, not proof of a connection: read the passage."
    if both := [r for r in ra if r[0] in ids]: return f"Read as: passages that write both “{a}” and “{b}”. {len(both)} in {len({r[1] for r in both})} files. {note}\n{files_of(both)}\n\n{show(both)}"
    if shared := {r[1] for r in ra} & paths:
        pick = [r for pair in zip(*[[r for r in rs if r[1] in shared] for rs in found]) for r in pair]
        return f"Read as: files that write both “{a}” and “{b}”, never in one passage. {note}\n" + "\n".join(f"- {p}" for p in sorted(shared)) + f"\n\n{show(pick)}"
    left, right = ({n: hits[0] for _, n, hits, _ in beside(db, rs, n)} for rs, n in zip(found, names))
    steps = [f"- {n}: beside “{a}” in {left[n][1]}, beside “{b}” in {right[n][1]}" for n in left if n in right][:8]
    return f"Read as: “{a}” and “{b}” are never in the same file. " + (f"Names written beside each of them. {note}\n" + "\n".join(steps) if steps else "No name is written beside both.") + f"\n\n{show([ra[0], rb[0]])}"


def asked_names(asked):
    m, out = PAIR.search(asked) or WHOLE.search(asked), []
    for name in filter(None, m.groups() if m else ()):
        words = name.strip(" ?.!\"“”").split()
        while words and words[0].lower() in STOP and words[0].islower(): words.pop(0)
        if not words: return []
        out.append(" ".join(words))
    return out


def respell(db, words):
    known, extra = None, []
    for w in words:
        if len(w) < 5 or not w.isalpha() or db.execute("SELECT 1 FROM parts WHERE parts MATCH ? LIMIT 1", (f'"{w}"*',)).fetchone(): continue
        known = known or {x for body, in db.execute("SELECT lower(body) FROM parts") for x in re.findall(r"[^\W\d_]{5,}", body)}
        extra += difflib.get_close_matches(w, [x for x in known if abs(len(x) - len(w)) < 3], 2, 0.8)
    return extra


def find(db, asked, near=None):
    names = asked_names(asked)
    if names and (answer := about(db, names)): return answer
    gone = [n for n in names if not named(db, n)]
    head = "Not written word for word in any readable file: " + ", ".join(f"“{n}”" for n in gone) + ". The passages below only match other words.\n\n" if gone else ""
    words = [w for w in dict.fromkeys(re.findall(r"\w+", asked.lower())) if w not in STOP] or re.findall(r"\w+", asked)
    if not words: return ""
    words += respell(db, words)
    rows = db.execute("SELECT parts.path, place, body, modified FROM parts JOIN notes ON notes.path = parts.path WHERE parts MATCH ? ORDER BY bm25(parts,1,4,3,1)", (" OR ".join(f'"{w}"' + "*" * (len(w) > 2) for w in words),))
    out, seen, used, more, room = [], set(), {}, {}, ROOM
    for path, place, body, modified in rows:
        if body in seen and body: continue
        seen.add(body)
        if used.get(path, 0) < PER_FILE and len(body) <= room: used[path] = used.get(path, 0) + 1; out.append(f"## {path}{' · ' * bool(place)}{place} ({modified[:10]})\n{body.strip()}\n"); room -= len(body)
        elif path not in used: more[path] = 1
    shown = head + "\n".join(out) + ("\nAlso: " + " · ".join(list(more)[:8]) if more else "")
    return shown + ((safely(near, asked, shown)[0] or "") if near else "")


def safely(use, *a):
    try: return use(*a), ""
    except Exception as e: print(f"graph.py: search by meaning failed, words only: {e!r}", file=sys.stderr); return None, repr(e)


def by_meaning(db, vault, use):
    if not (meaning and meaning.inside(CACHE)): return None, "not installed: run `graph.py setup`"
    return safely(lambda: use(meaning.Nearest(CACHE, vault, db.execute("SELECT parts.path, parts.title, place, body, modified FROM parts JOIN notes ON notes.path = parts.path WHERE body != ''").fetchall())))


def learned(vault):
    done, why = by_meaning(load(vault)[0], vault, lambda n: n.settle()); return done or {"on": False, "why": why}


def top(p): return p.split("/")[0] if "/" in p else HOME[:-3]


def shelves(boxes, gap):
    wide = max([w for _, w, _ in boxes] + [1.5 * math.sqrt(sum((w + gap) * (h + gap) for _, w, h in boxes))]); x = y = tall = across = 0; at = {}
    for name, w, h in boxes:
        if x and x + w > wide: x, y, tall = 0, y + tall + gap, 0
        at[name] = (x, y); across = max(across, x + w); x += w + gap; tall = max(tall, h)
    return at, across, y + tall


def tied(db, paths):
    ties = {tuple(sorted(l)) for l in db.execute("SELECT src, dst FROM links") if top(l[0]) != top(l[1]) and not any(map(is_index, l))}; called = [key(title(p)) for p in paths]
    for p in paths:
        name = title(p)
        if p.endswith(".md") and (" " in name or re.fullmatch(r"[A-Z]{3,}", name)) and not is_index(p) and called.count(key(name)) == 1: ties |= {tuple(sorted((p, r[1]))) for r in named(db, name) if top(r[1]) != top(p) and name in f"{r[1]} {r[2]} {r[3]}" and not is_index(r[1])}
    return sorted(ties & {(a, b) for a, b in ties if a in paths and b in paths})


def canvas(db, paint, repos):
    paths = [p for p, in db.execute("SELECT path FROM notes ORDER BY path")]; names = Names(dict.fromkeys(paths)); ties = [t for t in tied(db, paths) if not any(p.startswith(r) for p in t for r in repos)]; busy = [p for t in ties for p in t]
    folders = {}; nodes = [{"id": "about", "type": "text", "text": MAPNOTE, "x": 0, "y": -300, "width": 900, "height": 200}]; plans, sizes = {}, []
    for p in paths:
        if p != HOME: folders.setdefault(top(p), {}).setdefault("/".join(p.split("/")[1:-1][:1]), []).append(p)
    for t, subs in folders.items():
        rooms, inner = [], {}
        for sub, ps in subs.items():
            ps.sort(key=lambda p: (not is_index(p), -busy.count(p), p)); at, w, h = shelves([(p, *CARD) for p in ps], GAP); inner[sub] = at; rooms.append((sub, w + 2 * GAP, h + 2 * GAP))
        at, w, h = shelves(sorted(rooms, key=lambda r: (r[0] != "", -r[1] * r[2], r[0])), GAP * 3); plans[t] = (at, inner, {r[0]: r[1:] for r in rooms}); sizes.append((t, w + 2 * GAP, h + 5 * GAP))
    where, _, _ = shelves(sorted(sizes, key=lambda b: (-b[1] * b[2], b[0])), GAP * 5); size = {t: (w, h) for t, w, h in sizes}
    for t, (at, inner, rooms) in plans.items():
        (x, y), colour = where[t], f"#{paint.get(t, 0x8A867C):06x}"; nodes.append({"id": uid(t + "/"), "type": "group", "label": t, "x": x, "y": y, "width": size[t][0], "height": size[t][1], "color": colour})
        for sub, (dx, dy) in at.items():
            left, down = x + GAP + dx, y + 3 * GAP + dy
            if sub: nodes.append({"id": uid(f"{t}/{sub}/"), "type": "group", "label": sub, "x": left, "y": down, "width": rooms[sub][0], "height": rooms[sub][1], "color": colour})
            nodes += [{"id": uid(p), "type": "text", "text": ("# " if is_index(p) else "") + names.link(p), "x": left + GAP + cx, "y": down + GAP + cy, "width": CARD[0], "height": CARD[1], "color": colour} for p, (cx, cy) in inner[sub].items()]
    return json.dumps({"nodes": nodes, "edges": [{"id": uid(a + "+" + b), "fromNode": uid(a), "toNode": uid(b), "toEnd": "none"} for a, b in ties]}, ensure_ascii=False, indent=1), {"files": len(paths) - 1, "folders": sorted(folders), "links": len(ties)}


def uid(s): return hashlib.sha1(s.encode()).hexdigest()[:16]


def tint(vault):
    g = f"{vault}/.obsidian/graph.json"; old = json.load(open(g, encoding="utf-8")) if os.path.exists(g) else {}
    return {re.sub(r"\\(.)", r"\1", x["query"][7:-3]): x["color"]["rgb"] for x in colours(vault, old)["colorGroups"] if x["query"].startswith("path:/^") and x["query"].endswith("\\//")}


def draw(db, repos, vault):
    path = f"{vault}/{MAP}"; new, said = canvas(db, tint(vault), repos); old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as f: old = f.read()
        if json.dumps(MAPNOTE.split("\n")[0] + "\n")[:-1] not in old: return {"written": False, "why": "its first card no longer starts with # Map, so it is yours now"}
    return {"written": old != new and write(path, new, old), **said}


def evaluate(db, file, near=None, plain=False):
    with open(file, encoding="utf-8") as f: asked = [d for d in json.load(f) if not d.get("none")]
    got = [(d["q"], find(db, d["q"] if plain else d.get("ask", d["q"]), near)) for d in asked]; missed = [q for (q, out), d in zip(got, asked) if not all(re.search(m, out, re.I) for m in d["must"])]
    return json.dumps({"answered": len(asked) - len(missed), "of": len(asked), "average_characters": sum(len(o) for _, o in got) // max(1, len(got)), "missed": missed}, indent=1, ensure_ascii=False)


def main(a):
    sys.stdout.reconfigure(encoding="utf-8")
    vault = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    named = "--vault" in a
    if named and not "".join(a[a.index("--vault") + 1:][:1]).strip(): sys.exit("graph.py: --vault needs a folder.")
    if named: i = a.index("--vault"); vault = os.path.abspath(os.path.expanduser(a[i + 1])); del a[i:i + 2]
    if not a or a[0] not in ("sync", "find", "about", "links", "orphans", "sql", "eval", "setup") or (a[0] in ("find", "about", "links", "sql", "eval") and len(a) < 2): sys.exit(__doc__)
    if a[0] == "setup": return print(meaning.setup(CACHE) if meaning else sys.exit("graph.py: meaning.py is not beside this file, so search uses words only"))
    if a[0] in ("sync", "find", "eval") and meaning and meaning.python(CACHE) and not meaning.inside(CACHE) and not subprocess.call([meaning.python(CACHE), os.path.abspath(__file__), *a, *(["--vault", vault] if named else [])]): return
    if a[0] == "sync": return sync(vault, "--dry" in a)
    plain = a[0] == "eval" and "--plain" in a; a = [w for w in a if not (plain and w == "--plain")]; db, _ = load(vault, linked=not named or a[0] == "orphans"); arg = " ".join(a[1:])
    if a[0] in ("find", "eval"):
        near = by_meaning(db, vault, lambda n: n.beside)[0]
        return print(clean(find(db, arg, near)) if a[0] == "find" else evaluate(db, arg, near, plain))
    if a[0] == "about": return print(clean(about(db, arg.split("+")[:2])) or "Not written anywhere in the files that can be read. Closest: " + (", ".join(respell(db, re.findall(r"\w+", arg.lower()))) or "nothing") + ". `sync --dry` lists PDFs with no text.")
    if a[0] == "links":
        p = Names(dict.fromkeys(p for p, in db.execute("SELECT path FROM notes"))).resolve(arg, "") or sys.exit(f"graph.py: no file called {arg}")
        rows = [("->", d) for d, in db.execute("SELECT dst FROM links WHERE src=?", (p,))] + [("<-", s) for s, in db.execute("SELECT src FROM links WHERE dst=?", (p,))]
    elif a[0] == "orphans":
        rows = db.execute(ORPHANS, (HOME,))
    elif not re.match(r"\s*(select|with)\b", arg, re.I): sys.exit("graph.py: sql only reads, so start with SELECT. To change a note, edit its file.")
    else: db.commit(); db.execute("PRAGMA query_only=ON"); rows = db.execute(arg)
    for r in rows: print(clean("\t".join(str(x) for x in r)))


if __name__ == "__main__": main(sys.argv[1:])
