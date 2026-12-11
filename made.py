"""What was made, for you or your agent. Reads the saved scan, so it costs nothing.
   timeline made [today|yesterday|week|month|"Dec 6"] [--json]
   timeline made --renders [--kind image|video|pdf|page] [today|yesterday|week|month|"Dec 6"] [--json]   only finished work worth a look"""
import json, os, sys
import collect
raw = sys.argv[1:]; kind = None; session = None; args = []
KINDS = {"image": "img", "img": "img", "video": "vid", "vid": "vid", "pdf": "pdf", "page": "page"}
i = 0
while i < len(raw):
    a = raw[i]
    if a == "--kind" and i + 1 < len(raw): kind = KINDS.get(raw[i + 1].lower().rstrip("s")); i += 2; continue
    if a == "--session" and i + 1 < len(raw): session = raw[i + 1]; i += 2; continue
    if a not in ("--json", "--renders"): args.append(a)
    i += 1
renders = "--renders" in raw or kind is not None or session is not None
when = (args[0] if args else "today").lower()
cache = os.path.join(os.path.expanduser(os.environ.get("WORK_CACHE", "~/Library/Caches/work-timeline")), "scan-" + collect.fid(json.dumps([collect.ROOT, collect.DAYS, sorted(collect.ONLY)])) + ".json")
try:
    with open(cache) as f: data, paths, pagedirs = json.load(f)
    if renders and not any("renders" in d for d in data["days"]): raise OSError  # a scan from before Renders existed
except OSError:
    data, paths, pagedirs = collect.scan()
days = data["days"]
pick = days[-1:] if when == "today" else days[-2:-1] if when == "yesterday" else days[-7:] if when == "week" else days if when == "month" else [d for d in days if d["date"].lower() == when]
if not pick: sys.exit(f'timeline: no day "{when}". Try today, yesterday, week, month or a date like "{days[-1]["date"]}".')
if renders:
    mine = None
    if session:
        names = [s["id"] for s in data.get("sessions", [])]
        if session not in names: print(f"timeline: no renders found for session {session[:8]} yet (sessions are read from the transcripts, newest 3 days)"); sys.exit()
        mine = names.index(session); print("Session: " + data["sessions"][mine]["t"])
    def where(r): return os.path.join(pagedirs[r["i"]], "page.html") if r["k"] == "page" else paths.get(r["i"])
    out = [{"date": d["date"], "label": d["label"], "left_out": d.get("hid", {}), "renders": [{"kind": r["k"], "project": r["p"], "time": r["t"], "more_like_this": r.get("x", 0), "path": where(r)} for r in d.get("renders", []) if kind in (None, r["k"]) and (mine is None or mine in r.get("s", []))]} for d in reversed(pick)]
    if "--json" in raw: print(json.dumps({"as_of": data["built"], "days": out}, indent=1)); sys.exit()
    print(f"As of {data['built']}")
    for d in out:
        print(f"\n{d['label']}, {d['date']}: {len(d['renders'])}")
        for r in d["renders"]: print(f"  {r['kind']:5} {r['time']}  {r['project']}  {r['path']}" + (f"  (+{r['more_like_this']} like it)" if r["more_like_this"] else ""))
        if d["left_out"]: print("  left out: " + ", ".join(f"{v} {k}" for k, v in d["left_out"].items()))
    sys.exit()
out = [{"date": d["date"], "label": d["label"], "projects": [{"name": p["name"], "folder": paths.get(data["info"][p["name"]]["dir"]), "files_made": p["total"], "commits": p["log"], "newest": [paths[f["i"]] for f in p["files"][:3] if f["i"] in paths]} for p in d["projects"]]} for d in pick]
if "--json" in raw: print(json.dumps({"as_of": data["built"], "days": out}, indent=1)); sys.exit()
print(f"As of {data['built']}")
for d in out:
    print(f"\n{d['label']}, {d['date']}")
    for p in d["projects"]:
        print(f"- {p['name']}: {p['files_made']} files, {len(p['commits'])} commits shown")
        for s in p["commits"][:3]: print(f"    {s}")
        if p["newest"]: print(f"    newest: {p['newest'][0]}")
