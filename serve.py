"""Local only: 127.0.0.1, serves only files the scan listed, makes thumbnails on demand, opens project folders."""
import http.server, json, mimetypes, os, secrets, shutil, stat, subprocess, sys, tempfile, threading, time, urllib.parse
import collect, resume, drive, sessions
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.expanduser(os.environ.get("WORK_CACHE", "~/Library/Caches/work-timeline"))
PORT = int(os.environ.get("PORT", 47831)); TOKEN = secrets.token_urlsafe(24); SLOTS = threading.Semaphore(3); LOCK = threading.Lock()
STATE = {"data": None, "paths": {}, "pages": {}, "at": 0, "busy": False}
PAGE_ASSETS = collect.IMG + collect.VID + (".html", ".css", ".js", ".woff2", ".svg")
os.makedirs(CACHE, mode=0o700, exist_ok=True)
# The last scan is kept on disk, so the page opens at once and the new scan replaces it when it is ready.
def last():
    return os.path.join(CACHE, "scan-" + collect.fid(json.dumps([collect.ROOT, collect.DAYS, sorted(collect.ONLY)])) + ".json")
def publish(data, paths, pages, at):
    STATE.update(data=json.dumps(dict(data, token=TOKEN, rex=resume.available())).encode(), paths=paths, pages=pages, at=at)
def recall():
    try:
        with open(last()) as f: data, paths, pages = json.load(f)
        publish(data, paths, pages, 0)
    except (OSError, ValueError): pass
def refresh():
    try:
        asked = collect.DAYS; LAST = last()
        data, paths, pages = collect.scan()
        if not collect.ONLY:
            try: sessions.attach(data, paths, pages, sessions.scan(os.path.join(CACHE, "sessions.json")))
            except Exception as e: print("sessions:", e, flush=True)  # no session lens, the rest still shows
        publish(data, paths, pages, time.time())
        with open(os.open(LAST + ".part", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: json.dump([data, paths, pages], f)
        os.replace(LAST + ".part", LAST)
        threading.Thread(target=warm, args=(data, paths), daemon=True).start()
    finally:
        STATE["busy"] = False
    if asked != collect.DAYS: kick()   # the history length changed while this scan ran
WARM = threading.Lock()
def warm(data, paths):
    """Make the thumbnails people see first, one at a time, newest day first."""
    if not WARM.acquire(blocking=False): return
    try:
        for day in reversed(data["days"]):
            for p in day["projects"]:
                for i in [f["i"] for f in p["files"][:8]] + [g["thumb"] for g in p["pages"] if g["thumb"]]:
                    try: thumb(i, paths[i])
                    except (OSError, KeyError, subprocess.TimeoutExpired): pass
            for i in [r.get("thumb") or r["i"] for r in day.get("renders", [])[:24] if r["k"] != "page" or r.get("thumb")]:
                try: thumb(i, paths[i])
                except (OSError, KeyError, subprocess.TimeoutExpired): pass
    finally: WARM.release()
def kick():
    with LOCK:
        if not STATE["busy"]: STATE["busy"] = True; threading.Thread(target=refresh, daemon=True).start()
def work_file(path, top=None):
    """Resolve in-root links, then open each component without following any replacement links."""
    real = os.path.realpath(path)
    on_drive = top is None and drive.allowed(real)
    if not on_drive and not collect.beneath(real, collect.ROOT):
        raise FileNotFoundError(path)
    if top is not None and (not collect.beneath(real, top) or not real.lower().endswith(PAGE_ASSETS)):
        raise FileNotFoundError(path)
    if top is None and not on_drive and collect.SKIP.search(real[len(collect.ROOT.rstrip(os.sep)):]):
        raise FileNotFoundError(path)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parts = real.split(os.sep)[1:]
    directory = os.open(os.sep, flags)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory); directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    finally:
        os.close(directory)
    f = os.fdopen(fd, "rb")
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode): raise FileNotFoundError(path)
        return f
    except BaseException:
        f.close()
        raise
def known(i): return STATE["paths"].get(i) or drive.STATE["paths"].get(i)
def thumb(i, src):
    with work_file(src) as f:
        st = os.fstat(f.fileno()); out = os.path.join(CACHE, f"{i}-{st.st_dev}-{st.st_ino}-{st.st_mtime_ns}-{st.st_size}.jpg")
        if not os.path.exists(out):
            with SLOTS, tempfile.TemporaryDirectory(dir=CACHE) as tmpdir:
                tmp = os.path.join(tmpdir, "thumb.jpg"); fds = ()
                if drive.is_video(src):
                    fd = f.fileno(); fds = (fd,)
                    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", "0.3", "-i", f"/dev/fd/{fd}", "-frames:v", "1", "-vf", "scale=420:-2", tmp]
                elif src.lower().endswith(".pdf"):
                    # Quick Look draws page one; sips turns it into the same small JPEG as everything else.
                    pdf = os.path.join(tmpdir, "source.pdf")
                    with open(pdf, "wb") as copy: shutil.copyfileobj(f, copy)
                    ql = subprocess.run(["qlmanage", "-t", "-s", "560", "-o", tmpdir, pdf], capture_output=True, timeout=40)
                    png = pdf + ".png"
                    cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", "420", png, "--out", tmp] if os.path.isfile(png) else ["false"]
                else:
                    # sips needs a named image. Copy from the open file, never from its original path.
                    image = os.path.join(tmpdir, "source" + os.path.splitext(src)[1])
                    with open(image, "wb") as copy: shutil.copyfileobj(f, copy)
                    cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70", "-Z", "420", image, "--out", tmp]
                code = drive.run_tracked(cmd, 40, fds) if drive.allowed(src) else subprocess.run(cmd, capture_output=True, timeout=40, pass_fds=fds).returncode
                if code == 0 and os.path.isfile(tmp) and os.path.getsize(tmp): os.replace(tmp, out)
        return out if os.path.exists(out) else None
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def local(self):
        # Our own window sends no cross-site marker; a page on another site does, and is refused.
        return self.headers.get("Host", "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost") and self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")
    def hidden_in_film(self, path):
        """The film-safe server never answers anything about drives, opening or copying."""
        return collect.ONLY and (path in ("/volumes.json", "/drive.json", "/drive/status", "/token", "/open", "/openin", "/copy", "/resume", "/launch") or path.startswith("/drive/"))
    def send(self, code, body=b"", ctype="text/plain", extra=()):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("X-Frame-Options", "SAMEORIGIN")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.command != "HEAD" and self.wfile.write(body)
    def file(self, path, extra=()):
        with open(path, "rb") as f: return self.stream(f, path, extra)
    def stream(self, f, path, extra=()):
        size = os.fstat(f.fileno()).st_size; a, b = 0, size - 1; rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            lo, _, hi = rng[6:].split(",")[0].partition("-")
            try: a, b = (int(lo), int(hi) if hi else size - 1) if lo else (max(0, size - int(hi)), size - 1)
            except ValueError: return self.send(416)
            b = min(b, size - 1)
            if a > b: return self.send(416)
        self.send_response(206 if rng else 200); self.send_header("Content-Type", mimetypes.guess_type(path)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(b - a + 1)); self.send_header("Accept-Ranges", "bytes"); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("X-Frame-Options", "SAMEORIGIN")
        if rng: self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        for k, v in extra: self.send_header(k, v)
        self.end_headers()
        f.seek(a); left = b - a + 1
        while left > 0:
            chunk = f.read(min(262144, left))
            if not chunk: break
            self.wfile.write(chunk); left -= len(chunk)
    def do_GET(self):
        try:
            if not self.local(): return self.send(403)
            path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path); parts = path.split("/")
            if self.hidden_in_film(path): return self.send(404)
            if path in ("/", "/index.html", "/app.js", "/views.js", "/app.css"): return self.file(os.path.join(HERE, "web", path.lstrip("/") or "index.html"), [("Cache-Control", "no-store")])
            if path == "/token": return self.send(200, TOKEN.encode(), "text/plain", [("Cache-Control", "no-store")])
            if path == "/volumes.json": return self.send(200, json.dumps(drive.volumes()).encode(), "application/json", [("Cache-Control", "no-store")])
            if path == "/drive/status":
                if not drive.STATE["path"]: return self.send(404)
                drive.beat(); s = drive.STATE; return self.send(200, json.dumps({"path": s["path"], "state": s["state"], "found": s["found"], "folders": s["folders"]}).encode(), "application/json", [("Cache-Control", "no-store")])
            if path == "/drive.json":
                if not drive.STATE["path"]: return self.send(404)
                drive.beat(); return self.send(200, json.dumps(dict(drive.build(), token=TOKEN, rex=resume.available())).encode(), "application/json", [("Cache-Control", "no-store")])
            if path == "/data.json":
                if not STATE["data"]: kick(); return self.send(503)
                if time.time() - STATE["at"] > 300: kick()
                return self.send(200, STATE["data"], "application/json", [("Cache-Control", "no-store")])
            if parts[1] in ("t", "f") and len(parts) == 3:
                src = known(parts[2])
                if not src: return self.send(404)
                if parts[1] == "f":
                    try: f = work_file(src)
                    except OSError: return self.send(404)
                    with f: return self.stream(f, src)
                try: out = thumb(parts[2], src)
                except (OSError, subprocess.TimeoutExpired): return self.send(404)
                return self.file(out, [("Cache-Control", "max-age=86400")]) if out else self.send(404)
            if parts[1] == "p" and len(parts) >= 4:
                root = STATE["pages"].get(parts[2]); rel = parts[3:]
                if not root or any(s.startswith(".") for s in rel): return self.send(404)
                try:
                    full = os.path.realpath(os.path.join(root, *rel)); f = work_file(full, top=root)
                except (OSError, ValueError): return self.send(404)
                with f: return self.stream(f, full, [("Content-Security-Policy", "sandbox allow-scripts allow-popups")])
            self.send(404)
        except (BrokenPipeError, ConnectionResetError): pass
    def do_POST(self):
        if not self.local() or not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN): return self.send(403)
        if self.hidden_in_film(self.path): return self.send(404)
        try: n = int(self.headers.get("Content-Length", 0) or 0)
        except ValueError: return self.send(400)
        body = self.rfile.read(max(0, min(n, 4000)))
        if self.path in ("/drive/start", "/drive/stop"):
            try:
                if self.path == "/drive/stop": drive.stop(); return self.send(200)
                drive.start(json.loads(body)["id"]); return self.send(200)
            except (ValueError, KeyError, OSError): return self.send(400)
        try: asked = json.loads(body)["id"]; target = known(asked)
        except Exception: return self.send(400)
        if self.path == "/openin":
            try: how = json.loads(body)["how"]; target = known(json.loads(body)["id"])
            except Exception: return self.send(400)
            if not target or not os.path.exists(target) or collect.ONLY or how not in ("rex", "terminal"): return self.send(404)
            folder = target if os.path.isdir(target) else os.path.dirname(target)
            try:
                if how == "terminal": subprocess.run(["open", "-a", "Terminal", folder], timeout=10); return self.send(200)
                return self.send(200 if resume.shell_in(folder) else 502)
            except Exception: return self.send(502)
        if self.path == "/days":
            if str(asked) not in ("30", "90") or collect.ONLY: return self.send(400)
            os.makedirs(os.path.dirname(collect.DAYS_FILE), exist_ok=True)
            with open(collect.DAYS_FILE, "w") as f: f.write(str(asked))
            collect.DAYS = int(asked); recall(); STATE["at"] = 0; kick(); return self.send(200)
        if self.path not in ("/open", "/copy", "/resume", "/launch") or not target or not os.path.exists(target): return self.send(404)
        if self.path == "/resume":
            if collect.ONLY or not os.path.isdir(target) or drive.allowed(target): return self.send(403)
            try: return self.send(200 if resume.resume(target) else 502)
            except Exception: return self.send(502)
        if self.path == "/launch":
            if collect.ONLY or not os.path.isfile(target): return self.send(403)
            return self.send(200 if subprocess.run(["open", target], timeout=10).returncode == 0 else 502)
        if self.path == "/copy": subprocess.run(["pbcopy"], input=target.encode()); return self.send(200)
        subprocess.run(["open", target] if os.path.isdir(target) and not drive.allowed(target) else ["open", "-R", target]); self.send(200)
# The phone: the same pages, read only, on the tailnet address only. Opt in with `timeline remote on` (a file in ~/.config/work-timeline).
REMOTE_FLAG = os.path.expanduser("~/.config/work-timeline/remote"); REMOTE_PORT = 47833
def tailscale(*args):
    for exe in (shutil.which("tailscale"), "/Applications/Tailscale.app/Contents/MacOS/Tailscale"):
        if exe and os.path.exists(exe):
            try: return subprocess.run([exe, *args], capture_output=True, text=True, timeout=10).stdout
            except (OSError, subprocess.TimeoutExpired): return ""
    return ""
def user_of(ip):
    try: return str(json.loads(tailscale("whois", "--json", ip))["UserProfile"]["ID"])
    except (ValueError, KeyError, TypeError): return None
class HR(H):
    """Read only. A request is answered only when the tailnet says its device belongs to the same user as this Mac."""
    owner = None; seen = {}
    def local(self):
        ip = self.client_address[0]; ok, at = self.seen.get(ip, (False, 0))
        if time.time() - at > 60: ok = bool(self.owner) and user_of(ip) == self.owner; self.seen[ip] = (ok, time.time())
        return ok
    def hidden_in_film(self, path): return path in ("/token", "/open", "/openin", "/copy", "/resume", "/launch", "/jump", "/days", "/volumes.json", "/drive.json", "/drive/status", "/usage.json", "/now.json") or path.startswith("/drive/")
    def do_POST(self): self.send(403)
    def do_GET(self):
        if self.local() and urllib.parse.urlsplit(self.path).path == "/data.json":
            if not STATE["data"]: kick(); return self.send(503)
            if time.time() - STATE["at"] > 300: kick()
            d = json.loads(STATE["data"]); d.pop("token", None); d.update(remote=True, rex=False)
            return self.send(200, json.dumps(d).encode(), "application/json", [("Cache-Control", "no-store")])
        return super().do_GET()
def remote():
    """Bind to the tailnet address only, and keep trying: Tailscale is often not up yet at login."""
    if not os.path.exists(REMOTE_FLAG) or collect.ONLY: return
    while True:
        ip = next((w for w in tailscale("ip", "-4").split() if w.startswith("100.")), None)
        if ip:
            HR.owner = user_of(ip)
            if HR.owner:
                try: srv = http.server.ThreadingHTTPServer((ip, REMOTE_PORT), HR); print(f"phone: http://{ip}:{REMOTE_PORT}/", flush=True); return srv.serve_forever()
                except OSError as e: print("phone:", e, flush=True)
        time.sleep(30)
if __name__ == "__main__":
    threading.Thread(target=remote, daemon=True).start()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H); recall(); kick(); print(f"http://127.0.0.1:{PORT}/", flush=True); srv.serve_forever()
