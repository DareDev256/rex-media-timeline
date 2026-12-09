"""What was made, for you or your agent. Reads the saved scan, so it costs nothing.
   timeline made [today|yesterday|week|month|"Dec 6"] [--json]"""
import json, os, sys
import collect
args = [a for a in sys.argv[1:] if a != "--json"]; when = (args[0] if args else "today").lower()
cache = os.path.join(os.path.expanduser(os.environ.get("WORK_CACHE", "~/Library/Caches/work-timeline")), "scan-" + collect.fid(json.dumps([collect.ROOT, collect.DAYS, sorted(collect.ONLY)])) + ".json")
try:
    with open(cache) as f: data, paths, _ = json.load(f)
except OSError:
    data, paths, _ = collect.scan()
days = data["days"]
pick = days[-1:] if when == "today" else days[-2:-1] if when == "yesterday" else days[-7:] if when == "week" else days if when == "month" else [d for d in days if d["date"].lower() == when]
if not pick: sys.exit(f'timeline: no day "{when}". Try today, yesterday, week, month or a date like "{days[-1]["date"]}".')
out = [{"date": d["date"], "label": d["label"], "projects": [{"name": p["name"], "folder": paths.get(data["info"][p["name"]]["dir"]), "files_made": p["total"], "commits": p["log"], "newest": [paths[f["i"]] for f in p["files"][:3] if f["i"] in paths]} for p in d["projects"]]} for d in pick]
if "--json" in sys.argv: print(json.dumps({"as_of": data["built"], "days": out}, indent=1)); sys.exit()
print(f"As of {data['built']}")
for d in out:
    print(f"\n{d['label']}, {d['date']}")
    for p in d["projects"]:
        print(f"- {p['name']}: {p['files_made']} files, {len(p['commits'])} commits shown")
        for s in p["commits"][:3]: print(f"    {s}")
        if p["newest"]: print(f"    newest: {p['newest'][0]}")
