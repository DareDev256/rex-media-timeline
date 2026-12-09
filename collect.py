"""Read-only scan: media, local pages, your commits, a summary and links per project. Root: $WORK_ROOT or ~/Projects (category/project)."""
import collections, datetime as dt, hashlib, json, os, re, subprocess
ROOT = os.path.realpath(os.path.expanduser(os.environ.get("WORK_ROOT", "~/Projects"))); DAYS_FILE = os.path.expanduser("~/.config/work-timeline/days")
def saved_days():
    """30 or 90, as picked in Settings."""
    try:
        with open(DAYS_FILE) as f: return 90 if f.read().strip() == "90" else 30
    except OSError: return 30
DAYS = int(os.environ.get("WORK_DAYS", 0)) or saved_days()
ONLY = set(filter(None, os.environ.get("WORK_ONLY", "").split(",")))  # showcase: nothing but these projects
SKIP = re.compile(r"/(frames?|thumbs?|sprites?|tiles?|textures?|node_modules|public/assets|assets/ui|coverage|__snapshots__|test-results|fixtures|nsfw|vault|private|secrets|\.[^/]+)(/|$)", re.I)
VID = (".mp4", ".mov", ".webm"); IMG = (".png", ".jpg", ".jpeg", ".gif", ".webp")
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
def scan():
    now = dt.datetime.now(); first = now.date() - dt.timedelta(days=DAYS - 1); since = dt.datetime.combine(first, dt.time()).timestamp()
    data = collections.defaultdict(lambda: collections.defaultdict(lambda: {"media": [], "pages": [], "log": []})); where = {}; paths = {}; pagedirs = {}
    me = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()
    for cat in os.scandir(ROOT):
        category = os.path.realpath(cat.path)
        if cat.name.startswith(("_", ".")) or not beneath(category, ROOT) or not os.path.isdir(category): continue
        for pr in os.scandir(category):
            project = os.path.realpath(pr.path)
            if pr.name.startswith(".") or not beneath(project, ROOT) or not os.path.isdir(project): continue
            if ONLY and pr.name not in ONLY: continue
            if project in where.values(): continue  # a shortcut to a project already scanned
            name = pr.name if where.get(pr.name, project) == project else f"{cat.name}/{pr.name}"; where[name] = project
            for base, dirs, names in os.walk(project):
                dirs[:] = [d for d in dirs if d not in ("node_modules", "dist", "build", "venv") and not SKIP.search("/" + d + "/")]
                if SKIP.search(base[len(ROOT.rstrip(os.sep)):] + "/"): continue
                for n in names:
                    path = os.path.join(base, n); page = n == "page.html" and ("artifact-sources" in base or "docs/pages" in base)
                    if not (page or n.lower().endswith(IMG + VID)) or not inside(path, project): continue
                    try: st = os.stat(path)
                    except OSError: continue
                    if st.st_mtime >= since and (page or st.st_size >= 40_000): data[dt.date.fromtimestamp(st.st_mtime)][name]["pages" if page else "media"].append((st.st_mtime, path))
            if me and os.path.isdir(os.path.join(project, ".git")):
                r = subprocess.run(["git", "-C", project, "log", "--all", "--no-merges", f"--author={me}", f"--since={int(since)}", "--format=%at%x09%s"], capture_output=True, text=True, errors="replace")
                for line in r.stdout.splitlines():
                    at, _, s = line.partition("\t"); day = dt.date.fromtimestamp(int(at))
                    if day >= first and not s.startswith(("measure:", "wip", "index on", "untracked files")) and s not in data[day][name]["log"]: data[day][name]["log"].append(s)
    def item(m, p):
        i = fid(p); paths[i] = p
        return {"i": i, "n": os.path.basename(p), "v": int(p.lower().endswith(VID)), "t": dt.datetime.fromtimestamp(m).strftime("%H:%M")}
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
        seen = set()  # (file name, size): a copied folder repeats every picture; the shortest project name keeps it
        for name, d in sorted(data[day].items(), key=lambda kv: (len(kv[0]), kv[0])):
            media = []
            for m, p in sorted(d["media"], reverse=True):
                try: key = (os.path.basename(p), os.path.getsize(p))
                except OSError: continue
                if key not in seen: seen.add(key); media.append((m, p))
            if not (media or d["pages"] or d["log"]): continue
            shown, per = [], collections.Counter()
            for m, p in media:
                if per[os.path.dirname(p)] < 8: per[os.path.dirname(p)] += 1; shown.append((m, p))
                if len(shown) == 48: break
            projects.append({"name": name, "total": len(media), "commits": len(d["log"]), "log": d["log"][:6], "files": [item(m, p) for m, p in shown], "pages": [pageitem(m, p) for m, p in sorted(d["pages"], reverse=True)[:8]]})
        projects.sort(key=lambda p: (-bool(p["files"]), -(p["total"] + 20 * len(p["pages"]) + 3 * p["commits"])))
        label = "Today" if day == now.date() else "Yesterday" if day == now.date() - dt.timedelta(days=1) else day.strftime("%A")
        days.append({"label": label, "date": f"{day:%b %-d}", "projects": projects})
    if ONLY:  # showcase: pictures, project names and counts only
        for n in info: info[n].update(summary="", links=[])
        for day in days:
            for p in day["projects"]:
                p.update(log=[], pages=[])
                for f in p["files"]: f["n"] = ""
            day["projects"] = [p for p in day["projects"] if p["files"]]
    return {"built": f"{now:%b %-d %H:%M}", "days": days, "info": info, "showcase": bool(ONLY)}, paths, pagedirs
