"""Read-only scan: media, local pages, your commits, a summary and links per project. Root: $WORK_ROOT or ~/Projects (category/project)."""
import collections, datetime as dt, fnmatch, hashlib, json, os, re, subprocess
ROOT = os.path.realpath(os.path.expanduser(os.environ.get("WORK_ROOT", "~/Projects"))); DAYS_FILE = os.path.expanduser("~/.config/work-timeline/days")
def saved_days():
    """30 or 90, as picked in Settings."""
    try:
        with open(DAYS_FILE) as f: return 90 if f.read().strip() == "90" else 30
    except OSError: return 30
DAYS = int(os.environ.get("WORK_DAYS", 0)) or saved_days()
ONLY = set(filter(None, os.environ.get("WORK_ONLY", "").split(",")))  # showcase: nothing but these projects
SKIP = re.compile(r"/(frames?|thumbs?|sprites?|tiles?|textures?|node_modules|public/assets|assets/ui|coverage|__snapshots__|test-results|fixtures|[^/]*cache[^/]*|[^/]*frames[^/]*|tmp|temp|chunks?|segments?|vendor|site-packages|nsfw|vault|private|secrets|\.[^/]+)(/|$)", re.I)
VID = (".mp4", ".mov", ".webm"); IMG = (".png", ".jpg", ".jpeg", ".gif", ".webp"); PDF = (".pdf",)
# Renders: the finished work worth a look, a flat list per day. The scan keeps everything; worth() decides what is finished.
MINSIZE = {"img": 40_000, "vid": 250_000, "pdf": 20_000}
TESTDIR = re.compile(r"(^|/)(tests?|examples?|samples?|probes?)(?=/|$)", re.I)
DRAFT = re.compile(r"(^|/)(raw|clips|scenes|parts|public|src|sources?|inputs?|refs?|references?|research|examples?|templates?|samples?|tests?|probes?|scratch|drafts?|old|archive|backups?|screenshots?|shots?(-[a-z0-9]+)?|screens|stills|audit|qc|reviews?|critiques?|sheets?|contact-?sheets?|captures?|inbox)(/|$)", re.I)
PAGEDIR = re.compile(r"(^|/)(artifact-sources|docs/pages)(/|$)")
NAMED = re.compile(r"contact|strip|thumb|sprite|(^|[-_ ])tiles?([-_ ]|\d|$)|mask|matte|proxy|(^|[-_ ])frames?([-_ ]|\d|$)", re.I)
VERSION = re.compile(r"(?:^|[-_. ])(?:final|draft|wip|preview|v\d+|copy|\d+)(?=[-_. ]|$)")
SKIP_FILE = os.path.expanduser("~/.config/work-timeline/renders-skip.txt")  # your own folder names, one per line, * allowed
PER_PROJECT, PER_DAY = 12, 60
def own_skip():
    try:
        with open(SKIP_FILE) as f: return [l.strip().lower() for l in f if l.strip() and not l.startswith("#")]
    except OSError: return []
def worth(pool, extra=()):
    """Finished work worth a look. pool rows: (mtime, path, project, size, path below the project). Returns (rows, hidden) with rows (mtime, path, project, more, kind) newest first and hidden counting what each rule left out."""
    hid = collections.Counter(); keep = []
    posters = {(os.path.dirname(p), os.path.splitext(os.path.basename(p))[0].lower()) for m, p, pr, sz, rel in pool if p.lower().endswith(VID)}
    for m, p, proj, size, rel in pool:
        low = p.lower(); name = os.path.basename(p); stem = os.path.splitext(name)[0]; folder = os.path.dirname(rel)
        kind = "page" if name == "page.html" else "pdf" if low.endswith(PDF) else "vid" if low.endswith(VID) else "img"
        if kind != "page":
            if size < MINSIZE[kind]: hid["too small"] += 1; continue
            if kind == "img" and PAGEDIR.search(folder): hid["page pictures"] += 1; continue
            if DRAFT.search(TESTDIR.sub("/", folder) if kind == "vid" else folder): hid["draft folders"] += 1; continue  # a video in tests/ is still a finished cut (channel tests hold the latest)
            if any(fnmatch.fnmatch(part.lower(), x) for part in folder.split("/") for x in extra): hid["your list"] += 1; continue
            if NAMED.search(stem): hid["sheets and frames"] += 1; continue
            if kind == "img" and (os.path.dirname(p), stem.lower()) in posters: hid["poster frames"] += 1; continue
        keep.append([m, p, proj, 0, kind])
    runs = collections.defaultdict(list)
    for r in keep:
        if r[4] == "img": runs[(os.path.dirname(r[1]), re.sub(r"\d+", "#", os.path.basename(r[1])))].append(r)
    gone = set()
    for g in runs.values():
        if len(g) >= 6:
            g.sort(key=lambda r: -r[0]); g[0][3] = len(g) - 1; hid["numbered runs"] += len(g) - 1; gone.update(id(r) for r in g[1:])
    vers = collections.defaultdict(list)
    for r in keep:
        if r[4] in ("vid", "pdf") and id(r) not in gone: vers[(r[2], r[4], VERSION.sub("", os.path.splitext(os.path.basename(r[1]))[0].lower()))].append(r)
    for g in vers.values():
        if len(g) > 1:
            best = max(g, key=lambda r: ("final" in os.path.basename(r[1]).lower(), r[0])); hid["versions"] += len(g) - 1; gone.update(id(r) for r in g if r is not best)
    out, per = [], collections.Counter()
    for r in sorted((r for r in keep if id(r) not in gone), key=lambda r: -r[0]):
        if per[r[2]] >= PER_PROJECT or len(out) >= PER_DAY: hid["over the day cap"] += 1; continue
        per[r[2]] += 1; out.append(tuple(r))
    return out, dict(hid)
GENERIC = {"tools", "utilities", "games", "clients", "products", "website", "assets", "scripts", "agent", "docs"}
def fid(p): return hashlib.sha1(p.encode()).hexdigest()[:20]
def read(p, n=6000):
    try:
        with open(p, errors="replace") as f: return f.read(n)
    except OSError: return ""
def beneath(p, top): return p.startswith(top.rstrip(os.sep) + os.sep) and p != top
def inside(p, top):
    """A real file that, links followed, still sits in this project and outside the skipped folders."""
    real = os.path.realpath(p); top = os.path.realpath(top)
    return os.path.isfile(real) and beneath(real, top) and not SKIP.search(real[len(top):])
def summary(path):
    text = re.sub(r"<!--.*?-->|<[^>]+>|```.*?```|\[!\[.*?\]\(.*?\)\]\(.*?\)|!\[.*?\]\(.*?\)", "", read(os.path.join(path, "README.md")), flags=re.S)
    for para in re.split(r"\n\s*\n", text):
        s = " ".join(para.split())
        if len(s) > 40 and not s.startswith(("#", "|", "-", "*   ", "---")): return re.sub(r"\[([^\]]*)\]\([^)]*\)|[*`_>]", lambda m: m.group(1) or "", s)[:320]
    try: return json.loads(read(os.path.join(path, "package.json")))["description"][:320]
    except Exception: return ""
EXTRA_FILE = os.path.expanduser("~/.config/work-timeline/roots.txt")  # more folders to read, one per line; each folder's children are projects
def extra_roots():
    out = []
    try:
        for line in open(EXTRA_FILE, encoding="utf-8"):
            line = line.split("#")[0].strip()
            p = os.path.realpath(os.path.expanduser(line)) if line else ""
            if p and os.path.isdir(p) and p != ROOT and not beneath(p, ROOT) and p != os.path.expanduser("~") and p != "/": out.append(p)
    except OSError: pass
    return out
def scan():
    now = dt.datetime.now(); first = now.date() - dt.timedelta(days=DAYS - 1); since = dt.datetime.combine(first, dt.time()).timestamp()
    data = collections.defaultdict(lambda: collections.defaultdict(lambda: {"media": [], "pages": [], "pdfs": [], "log": []})); where = {}; paths = {}; pagedirs = {}; SIZES = {}
    me = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()
    cats = [(c.name, os.path.realpath(c.path), ROOT, True) for c in os.scandir(ROOT)] + [(os.path.basename(x.rstrip(os.sep)), x, x, False) for x in extra_roots()]
    for cat_name, category, top, check in cats:
        if cat_name.startswith(("_", ".")) or (check and not beneath(category, top)) or not os.path.isdir(category): continue
        for pr in os.scandir(category):
            project = os.path.realpath(pr.path)
            if pr.name.startswith(".") or not beneath(project, top) or not os.path.isdir(project): continue
            if ONLY and pr.name not in ONLY: continue
            if project in where.values(): continue  # a shortcut to a project already scanned
            name = pr.name if where.get(pr.name, project) == project else f"{cat_name}/{pr.name}"; where[name] = project
            for base, dirs, names in os.walk(project):
                dirs[:] = [d for d in dirs if d not in ("node_modules", "dist", "build", "venv") and not SKIP.search("/" + d + "/")]
                if SKIP.search(base[len(top.rstrip(os.sep)):] + "/"): continue
                for n in names:
                    path = os.path.join(base, n); page = n == "page.html" and ("artifact-sources" in base or "docs/pages" in base)
                    if not (page or n.lower().endswith(IMG + VID + PDF)) or not inside(path, project): continue
                    try: st = os.stat(path)
                    except OSError: continue
                    pdf = n.lower().endswith(PDF)
                    if st.st_mtime >= since and (page or st.st_size >= (20_000 if pdf else 40_000)): SIZES[path] = st.st_size; data[dt.date.fromtimestamp(st.st_mtime)][name]["pages" if page else "pdfs" if pdf else "media"].append((st.st_mtime, path))
            if me and os.path.isdir(os.path.join(project, ".git")):
                r = subprocess.run(["git", "-C", project, "log", "--all", "--no-merges", f"--author={me}", f"--since={int(since)}", "--format=%at%x09%s"], capture_output=True, text=True, errors="replace")
                for line in r.stdout.splitlines():
                    at, _, s = line.partition("\t"); day = dt.date.fromtimestamp(int(at))
                    if day >= first and not s.startswith(("measure:", "wip", "index on", "untracked files")) and s not in data[day][name]["log"]: data[day][name]["log"].append(s)
    def item(m, p):
        i = fid(p); paths[i] = p
        return {"i": i, "n": os.path.basename(p), "v": int(p.lower().endswith(VID)), "k": "pdf" if p.lower().endswith(PDF) else "vid" if p.lower().endswith(VID) else "img", "t": dt.datetime.fromtimestamp(m).strftime("%H:%M")}
    def pageitem(m, p):
        d = os.path.dirname(p); i = fid(p); pagedirs[i] = os.path.realpath(d)
        pics = []
        try: names = os.listdir(d)
        except OSError: names = []
        for n in names:
            candidate = os.path.join(d, n)
            if not n.lower().endswith(IMG) or not inside(candidate, d): continue
            try: pics.append((os.path.getsize(candidate), candidate))
            except OSError: continue
        pics.sort(key=lambda x: -x[0])
        title = re.search(r"<title>(.*?)</title>", read(p, 20000), re.S)
        return {"i": i, "n": (title.group(1).strip() if title else os.path.basename(d))[:80], "thumb": item(m, pics[0][1])["i"] if pics else None}
    active = {n for day in data.values() for n in day}
    docs = {n: (read(os.path.join(where[n], "README.md")) + read(os.path.join(where[n], "CLAUDE.md"))).lower() for n in active}
    links = collections.defaultdict(dict)
    for a in active:
        for b in active:
            if a == b or b.lower() in GENERIC or len(b) < 5: continue
            if re.search(r"(?<![\w.-])" + re.escape(b.lower()) + r"(?![\w-])", docs[a]): links[a][b] = "named in its notes"; links[b].setdefault(a, "mentions this")
            elif len(a.split("-")[0]) >= 4 and a.split("-")[0] == b.split("-")[0] and a.split("-")[0] not in ("the", "game", "project"): links[a].setdefault(b, "same family")
    info = {n: {"summary": summary(where[n]), "dir": fid(where[n]), "links": [{"n": b, "why": w} for b, w in sorted(links[n].items())][:8]} for n in active}
    for n in active: paths[info[n]["dir"]] = where[n]
    days = []
    for k in range(DAYS):
        day = first + dt.timedelta(days=k); projects = []
        seen = set(); pool = []  # (file name, size): a copied folder repeats every picture; the shortest project name keeps it
        skips = own_skip()
        for name, d in sorted(data[day].items(), key=lambda kv: (len(kv[0]), kv[0])):
            media = []
            for m, p in sorted(d["media"], reverse=True):
                try: key = (os.path.basename(p), os.path.getsize(p))
                except OSError: continue
                if key not in seen: seen.add(key); media.append((m, p))
            pdfs = []
            for m, p in sorted(d["pdfs"], reverse=True):
                try: key = (os.path.basename(p), os.path.getsize(p))
                except OSError: continue
                if key not in seen: seen.add(key); pdfs.append((m, p))
            pool += [(m, p, name, SIZES.get(p, 0), os.path.relpath(p, where[name])) for m, p in media + pdfs + d["pages"]]
            if not (media or d["pages"] or d["log"]): continue
            shown, per = [], collections.Counter()
            for m, p in media:
                if per[os.path.dirname(p)] < 8: per[os.path.dirname(p)] += 1; shown.append((m, p))
                if len(shown) == 48: break
            projects.append({"name": name, "total": len(media), "commits": len(d["log"]), "log": d["log"][:6], "files": [item(m, p) for m, p in shown], "pages": [pageitem(m, p) for m, p in sorted(d["pages"], reverse=True)[:8]]})
        made, hid = worth(pool, skips); renders = []
        for m, p, name, more, kind in made:
            r = pageitem(m, p) if kind == "page" else item(m, p)
            r.update(k=kind, p=name, t=dt.datetime.fromtimestamp(m).strftime("%H:%M"))
            if more: r["x"] = more
            renders.append(r)
        projects.sort(key=lambda p: (-bool(p["files"]), -(p["total"] + 20 * len(p["pages"]) + 3 * p["commits"])))
        label = "Today" if day == now.date() else "Yesterday" if day == now.date() - dt.timedelta(days=1) else day.strftime("%A")
        days.append({"label": label, "date": f"{day:%b %-d}", "projects": projects, "renders": renders, "hid": hid})
    if ONLY:  # showcase: pictures, project names and counts only
        for n in info: info[n].update(summary="", links=[])
        for day in days:
            for p in day["projects"]:
                p.update(log=[], pages=[])
                for f in p["files"]: f["n"] = ""
            day["renders"] = [dict(r, n="", p="") for r in day["renders"] if r["k"] in ("img", "vid")]
            day["projects"] = [p for p in day["projects"] if p["files"]]
    return {"built": f"{now:%b %-d %H:%M}", "at": int(now.timestamp()), "days": days, "info": info, "showcase": bool(ONLY)}, paths, pagedirs
