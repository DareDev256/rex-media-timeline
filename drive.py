"""Read-only look at a drive or folder: every picture and clip as stacks by shoot day. Writes nothing to the drive.
It runs only while the window asks for it (a heartbeat), and Stop ends it at once."""
import collections, datetime as dt, os, subprocess, threading, time
import collect
VIDEO = (".mp4", ".mov", ".m4v", ".mxf", ".mts", ".m2ts", ".avi", ".mkv", ".webm", ".mpg", ".mpeg")
PHOTO = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".tif", ".tiff", ".dng", ".arw", ".cr2", ".cr3", ".nef", ".raf")
MEDIA = VIDEO + PHOTO
BUNDLES = (".app", ".photoslibrary", ".fcpbundle", ".imovielibrary", ".lrdata", ".lrcat", ".xcodeproj", ".framework", ".bundle")
NOT_THESE = {"$RECYCLE.BIN", "System Volume Information", "node_modules", "Backups.backupdb"}
DENY = (".ssh", ".secrets", ".gnupg", ".aws", ".config", "Library", "Keychains")
DENY_LOW = {x.lower() for x in DENY} | {".kube", ".docker", ".netrc", ".gitconfig"}
PROXY_DIRS = ("proxy", "proxies", "proxy media", "transcoded media")
STATE = {"path": None, "stop": threading.Event(), "seen": 0.0, "found": 0, "folders": 0, "state": "idle", "built": None, "paths": {}, "ver": 0, "started": 0.0}
PROCS = set(); PLOCK = threading.Lock(); FILES = {}

def is_video(p): return p.lower().endswith(VIDEO)
def allowed(path):
    """Only the drive being shown (and what is in it)."""
    root = STATE["path"]; real = os.path.realpath(path)
    return bool(root) and (real == root or real.startswith(root.rstrip(os.sep) + os.sep))
def pickable(path):
    real = os.path.realpath(path)
    if not os.path.isdir(real): return False
    parts = real.split(os.sep)
    if any(x.lower() in DENY_LOW for x in parts) or real.startswith(("/System", "/private", "/etc", "/usr", "/bin", "/sbin", "/var")): return False
    home = os.path.realpath(os.path.expanduser("~"))
    return real.startswith("/Volumes/") or real == home or real.startswith(home + os.sep)

def volumes():
    """Drives that are not the Mac's own disk."""
    out = []
    try: boot = os.stat("/").st_dev
    except OSError: return out
    for e in sorted(os.scandir("/Volumes"), key=lambda e: e.name):
        try:
            if not os.path.ismount(e.path) or os.stat(e.path).st_dev == boot: continue
            s = os.statvfs(e.path)
            if e.name == "Recovery" or e.name.startswith("Time Machine") or s.f_bavail == 0: continue
            out.append({"name": e.name, "path": os.path.realpath(e.path), "size": s.f_blocks * s.f_frsize, "free": s.f_bavail * s.f_frsize})
        except OSError: continue
    return out

def kill_all():
    with PLOCK:
        for p in list(PROCS):
            try: p.kill()
            except OSError: pass
        PROCS.clear()
def run_tracked(cmd, timeout, pass_fds=()):
    """A thumbnail job Stop can end at once."""
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, pass_fds=pass_fds)
    with PLOCK: PROCS.add(p)
    try: return p.wait(timeout=timeout)
    except subprocess.TimeoutExpired: p.kill(); raise
    finally:
        with PLOCK: PROCS.discard(p)

def stop(why="stopped"):
    STATE["stop"].set(); kill_all()
    if STATE["state"] == "reading": STATE["state"] = why
def start(path):
    path = os.path.realpath(path)
    if not pickable(path): raise ValueError("not a folder or drive that can be shown")
    stop("replaced"); STATE["stop"] = stop_ev = threading.Event()
    FILES.clear(); PROXIES.clear(); CACHE.update(key=None, out=None); STATE.update(path=path, seen=time.time(), found=0, folders=0, state="reading", built=None, paths={}, ver=0, started=time.time())
    threading.Thread(target=walk, args=(path, stop_ev), daemon=True).start()
def beat(): STATE["seen"] = time.time()

def walk(root, ev):
    try:
        stack = [root]
        while stack:
            if ev.is_set() or STATE["stop"] is not ev: return
            if time.time() - STATE["seen"] > 25: STATE["state"] = "stopped: window closed"; return
            d = stack.pop()
            try: entries = list(os.scandir(d))
            except OSError: continue
            names = {e.name.lower() for e in entries}
            for e in entries:
                if ev.is_set() or STATE["stop"] is not ev: return
                n = e.name
                if n.startswith(".") or n in NOT_THESE: continue
                try:
                    if e.is_dir(follow_symlinks=False):
                        if not n.lower().endswith(BUNDLES): stack.append(e.path)
                    elif n.lower().endswith(MEDIA) and e.is_file(follow_symlinks=False):
                        st = e.stat(follow_symlinks=False)
                        if st.st_size < 30_000: continue
                        FILES.setdefault(d, []).append((st.st_mtime, e.path, st.st_size)); STATE["found"] += 1; STATE["ver"] += 1
                except OSError: continue
            STATE["folders"] = len(FILES)
        if not ev.is_set() and STATE["stop"] is ev: STATE["state"] = "done"
    except Exception as x: STATE["state"] = f"stopped: {type(x).__name__}"

def proxy_for(path):
    """A proxy the camera or the editor already made: same name in a Proxy folder, or GoPro's .LRV. Never generated here."""
    base, name = os.path.split(path); stem = os.path.splitext(name)[0]
    try:
        for sub in os.listdir(base):
            if sub.lower() in PROXY_DIRS:
                for ext in (".mov", ".mp4"):
                    c = os.path.join(base, sub, stem + ext)
                    if os.path.isfile(c) and not os.path.islink(c): return c
        if is_video(path):
            for ext in (".LRV", ".lrv"):
                c = os.path.join(base, stem + ext)
                if os.path.isfile(c) and not os.path.islink(c): return c
    except OSError: pass
    return None

CACHE = {"key": None, "out": None}; PROXIES = {}
BLOCK = threading.Lock()
def build():
    """Rebuilt only when something new was found; a refresh with nothing new costs nothing."""
    key = (STATE["path"], STATE["ver"], STATE["state"])
    with BLOCK:
        if CACHE["key"] != key: CACHE.update(key=key, out=_build())
        return CACHE["out"]
def _build():
    """The same shape the page already reads: days of folders of files. Only days that have something."""
    now = dt.datetime.now(); by_day = collections.defaultdict(lambda: collections.defaultdict(list)); paths = {}
    for folder, files in list(FILES.items()):
        rel = os.path.relpath(folder, STATE["path"]); label = os.path.basename(STATE["path"]) if rel == "." else "/".join(rel.split(os.sep)[-2:])
        for m, p, size in files: by_day[dt.date.fromtimestamp(m)][(label, folder)].append((m, p, size))
    days = []; info = {}; keys = sorted(by_day, reverse=True); hidden = max(0, len(keys) - 90)
    for day in sorted(keys[:90]):
        projects = []
        for (label, folder), files in sorted(by_day[day].items(), key=lambda kv: -len(kv[1])):
            files.sort(reverse=True); shown = files[:48]; items = []
            for m, p, size in shown:
                i = collect.fid(p); paths[i] = p
                it = {"i": i, "n": os.path.basename(p), "v": int(is_video(p)), "t": dt.datetime.fromtimestamp(m).strftime("%H:%M")}
                if it["v"] and (size > 300_000_000 or not p.lower().endswith((".mp4", ".mov", ".m4v"))): it["np"] = 1   # too big or not playable here: no hover-play unless a proxy exists
                if it["v"]:
                    px = PROXIES[p] if p in PROXIES else PROXIES.setdefault(p, proxy_for(p))
                    if px: pid = collect.fid(px); paths[pid] = px; it["pv"] = pid
                items.append(it)
            projects.append({"name": label, "total": len(files), "commits": 0, "log": [], "files": items, "pages": []})
            info.setdefault(label, {"summary": folder, "dir": collect.fid(folder), "links": []}); paths[collect.fid(folder)] = folder
        days.append({"label": day.strftime("%A"), "date": f"{day:%b %-d %Y}", "projects": projects})
    STATE["paths"] = paths
    name = os.path.basename(STATE["path"].rstrip(os.sep)) or STATE["path"]
    return {"built": f"{now:%b %-d %H:%M:%S}", "days": days, "info": info, "showcase": False,
            "drive": {"name": name, "path": STATE["path"], "state": STATE["state"], "found": STATE["found"], "folders": STATE["folders"], "older": hidden}}
