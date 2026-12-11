"""Which agent session made which file. Reads the local session transcripts (Claude Code's, under ~/.claude/projects) for media paths; nothing leaves the Mac.
A path counts when a session wrote it, printed it or named it. Only transcripts changed in the last few days are read, and only the part added since the last read."""
import glob, json, os, re, time
ROOT = os.path.expanduser(os.environ.get("AGENT_SESSIONS", "~/.claude/projects")); DAYS = 3
HOME = os.path.expanduser("~").encode()
EXT = re.compile(rb'(?:\.(?:png|jpe?g|webp|gif|mp4|mov|webm|pdf)|/page\.html)(?![\w/])', re.I)  # rare, so find these first and walk back to the start of the path
TAIL = re.compile(rb'[^\s"\'`\\:;,()<>|*?]*$')
def paths_in(body):
    for m in EXT.finditer(body):
        s = m.start(); p = TAIL.search(body, max(0, s - 400), s)
        p = (p.group(0) if p else b"") + m.group(0)
        if p[:1] in (b"/", b"~") and len(p) > 6: yield p
TITLE = re.compile(rb'"aiTitle":"((?:[^"\\]|\\.)*)"')
def load(cache):
    try:
        with open(cache) as f: return json.load(f)
    except (OSError, ValueError): return {}
def read_new(fp, e):
    size = os.path.getsize(fp)
    if size < e["off"]: e.update(off=0, paths=[], title="")
    if size == e["off"]: return
    with open(fp, "rb") as f:
        f.seek(e["off"]); chunk = f.read(size - e["off"])
    cut = chunk.rfind(b"\n") + 1  # whole lines only, the rest is read next time
    if not cut: return
    body = chunk[:cut]; have = set(e["paths"])
    for p in paths_in(body):
        p = (HOME + p[1:] if p.startswith(b"~") else p).decode("utf-8", "ignore")
        if p not in have: have.add(p)
    e["paths"] = sorted(have)
    t = None
    for t in TITLE.finditer(body): pass
    if t:
        try: e["title"] = json.loads('"' + t.group(1).decode("utf-8", "ignore") + '"')
        except ValueError: pass
    e["off"] += cut
def scan(cache):
    """{session id: {"title", "at", "paths"}} for transcripts changed in the last DAYS days."""
    since = time.time() - DAYS * 86400; state = load(cache); keep = {}
    for fp in glob.glob(os.path.join(ROOT, "*", "*.jsonl")):  # top level only: subagent logs live deeper
        try: mt = os.path.getmtime(fp)
        except OSError: continue
        if mt < since: continue
        e = state.get(fp) or {"off": 0, "paths": [], "title": ""}
        try: read_new(fp, e)
        except OSError: continue
        e["at"] = mt; keep[fp] = e
    tmp = cache + ".part"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump(keep, f)
    os.replace(tmp, cache)
    return {os.path.basename(fp)[:-6]: {"title": e["title"], "at": e["at"], "paths": e["paths"]} for fp, e in keep.items()}
def attach(data, paths, pages, found):
    """Give every render the sessions that made it (data["days"][i]["renders"][j]["s"]) and list those sessions in data["sessions"]."""
    by_name = {}
    for d in data["days"]:
        for r in d.get("renders", []):
            p = os.path.join(pages[r["i"]], "page.html") if r["k"] == "page" else paths.get(r["i"])
            if p: by_name.setdefault(os.path.basename(p), []).append((r, os.path.realpath(p)))
    hit = {}
    for sid, s in found.items():
        for raw in s["paths"]:
            for r, real in by_name.get(os.path.basename(raw), ()):
                if raw == real or os.path.realpath(raw) == real: hit.setdefault(sid, set()).add(id(r)); r.setdefault("_s", set()).add(sid)
    order = sorted(hit, key=lambda k: -found[k]["at"])
    data["sessions"] = [{"id": k, "t": found[k]["title"] or k[:8], "at": int(found[k]["at"]), "n": len(hit[k])} for k in order]
    idx = {k: n for n, k in enumerate(order)}
    for d in data["days"]:
        for r in d.get("renders", []):
            ids = r.pop("_s", None)
            if ids: r["s"] = sorted(idx[k] for k in ids)
