"""Resume: a new Rex session in the project's folder with an agent already reading where it stands, then take the app there.
Rex is optional. Without its command line tool the buttons that need it are hidden."""
import json, os, shutil, subprocess, time
REX = os.environ.get("REX_CLI") or shutil.which("rex") or os.path.expanduser("~/.local/bin/rex")
REX_APP = "com.superlogical.rex"
AGENT = os.environ.get("TIMELINE_AGENT", "claude")
GO = os.path.join(os.path.expanduser(os.environ.get("WORK_CACHE", "~/Library/Caches/work-timeline")), "go")
# Fixed wording on purpose: commit messages and file names from a repo never become instructions to an agent.
ASK = "Pick up this project. Read its README and recent git log, then tell me in five lines where it stands and the one next step. Change nothing until I say."
def available():
    """Rex's command line tool is installed."""
    return os.path.isfile(REX) and os.access(REX, os.X_OK)
def run(*args):
    env = {k: v for k, v in os.environ.items() if k not in ("REX_SESSION", "REX_BLOCK")}
    return subprocess.run([REX, *args], capture_output=True, text=True, timeout=15, env=env)
def resume(folder):
    if not rex_open(): return False
    label = os.path.basename(folder.rstrip("/")).replace("-", " ").replace("_", " ").strip() or "project"
    made = run("new", label, "-c", folder, "--keep-open", "--interactive", "--json", "--", AGENT, ASK)
    if made.returncode: return False
    found = json.loads(made.stdout)
    sid = found.get("session_id") or found.get("session", {}).get("session_id")
    if not sid: return False
    go(sid)
    return sid
def go(sid):
    """Take the Rex app to a session (only ever on a click)."""
    if os.environ.get("TIMELINE_NO_FOCUS"): return True
    os.makedirs(os.path.dirname(GO), mode=0o700, exist_ok=True)
    with open(GO, "w") as f: f.write(sid)
    apps = [c for c in json.loads(run("client", "list", "--json").stdout).get("clients", []) if c.get("kind") == "app"]
    if apps:
        run("do", "-C", apps[0].get("label") or apps[0]["client_id"], "timeline_go")
        subprocess.run(["osascript", "-e", f'tell application id "{REX_APP}" to activate'], capture_output=True, timeout=10)
    return bool(apps)

def rex_open():
    """Rex running? If not, start it and wait up to 10 s."""
    if not available(): return False
    def up():
        try: return run("whoami", "--json").returncode == 0
        except Exception: return False
    if up(): return True
    subprocess.run(["open", "-g", "-b", REX_APP], capture_output=True, timeout=10)
    for _ in range(20):
        time.sleep(0.5)
        if up(): return True
    return False
def shell_in(folder):
    """Open the folder as a plain Rex shell (no agent) and take the app there."""
    if not rex_open(): return False
    label = os.path.basename(folder.rstrip("/")).replace("-", " ").replace("_", " ").strip() or "folder"
    made = run("new", label, "-c", folder, "--keep-open", "--json")
    if made.returncode: return False
    found = json.loads(made.stdout); sid = found.get("session_id") or found.get("session", {}).get("session_id")
    return go(sid) and sid if sid else False
