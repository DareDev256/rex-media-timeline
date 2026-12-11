<p align="center"><img src="assets/icon-1024.png" width="148" alt="Visualogical icon: a picture card above a timeline with a red playhead"></p>

<h1 align="center">Visualogical</h1>

<p align="center">Everything you made, by day. A Mac window that turns the pictures, clips, pages and commits in your project folders into a timeline you can fly through. Local only.</p>

<p align="center">
<a href="https://github.com/DareDev256/rex-media-timeline/actions/workflows/ci.yml"><img src="https://github.com/DareDev256/rex-media-timeline/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<img src="https://img.shields.io/badge/platform-macOS-black" alt="Platform: macOS">
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
</p>

<p align="center"><img src="assets/demo.gif" width="800" alt="The Wall view scrolling back through a month of work, one column of pictures per day"></p>
<p align="center"><a href="assets/demo.mp4">The same clip at full quality (MP4, 1920 x 1080, 4 s, no sound)</a></p>

## What it does

- **Reads your project folders.** It looks in `~/Projects` (or `WORK_ROOT`), two levels deep: `<category>/<project>`. Every picture and clip (`png jpg jpeg gif webp mp4 mov webm`) of 40 KB or more that changed in the last 30 days (90 in Settings) lands on the day it was last saved, stacked by project. It also shows your own git commits in each project, matched on `git config --global user.name`, and local HTML pages saved as `page.html` inside a `docs/pages` or `artifact-sources` folder.
- **Five views of the same scan.** Canvas (stacks you drag, flick and pinch), Wall (a column a day), Tracks (projects as rows, like an editing timeline), Day (one day, big) and Scroll. A strip along the bottom scrubs through the days. Filter to Images, Videos or Pages, or press `/` to find a project.
- **Renders.** Press `R` (or the screen button) for the finished work only: images, videos, PDFs and pages, one grid per day, newest first, with a chip per project. Drafts, contact sheets, frames, numbered runs and old versions are left out, and a line at the bottom counts what each rule hid. `visualogical renders pdf week` prints the same list and opens the window on it. Add folder names to leave out to `~/.config/work-timeline/renders-skip.txt`.
- **This session, and the phone.** Renders shows one chip per agent session that made, printed or named a render (it reads Claude Code's local session transcripts; nothing leaves the Mac). `visualogical remote on` also serves the pages read only to your phone over Tailscale: bound to the Tailscale address only, and each request is checked with `tailscale whois` so only your own devices are answered. `visualogical remote` prints the address.
- **Open a stack.** Click one to spread it: the opening paragraph of the project's README, its commits, links to related projects (one names the other in its README, or they share a name prefix) and its pictures, up to 48 a day. Clips play on hover. Click a picture for a large view with Copy path and Show in Finder. Every project has Terminal and Open folder buttons.
- **Drives and folders, read only.** The drive button lists plugged-in drives, and inside the Mac window "Choose a folder" opens any folder in your home folder. Each one shows as picture stacks by shoot day. Proxies a camera or editor already made (a `Proxy` folder, GoPro `.LRV` files) play on hover; none are generated.
- **A film-safe showcase.** `visualogical showcase` (or the camera button) starts a second copy that shows only the projects listed in `~/.config/work-timeline/showcase.txt`, with no file names, commit messages, summaries, drives, or open and copy buttons. Safe to screen record.
- **A text answer for you or an agent.** `visualogical made [today|yesterday|week|month] [--json]` prints what was made, from the saved scan, so it costs nothing.
- **A floating Mac window.** It opens with a spring at about two thirds of the screen, then keeps the size and place you leave it at, and the page keeps its view. `⌘W` or `⌘M` tucks it away, `⌃⌥V` brings it back from any app (or click its icon in the menu bar), and `⌘,` opens Settings. The last scan is saved, so the window opens at once and a fresh scan replaces it in the background.

### With Rex (optional)

Rex is the terminal app this was built beside, and `rex.lua` is the glue. If you use it:

- A small orb sits in Rex's sidebar footer while Rex is in front (at the top edge of the window when the sidebar is hidden). Click it to open the window, right-click it for Settings.
- New pictures and clips saved under `~/Projects` put a pink dot on the orb; hover it to see the last four, or set them to pop up on their own. Plugging in a drive puts a blue dot on it and shows the drive's name; click to open it.
- `rex.lua` adds a key to open or tuck away the window and a key for the showcase.
- When Rex's command line tool is installed, each project also gets **Open in Rex** (a shell in that folder) and **Resume in Claude** (a new Rex session that runs `claude` in that folder with a fixed prompt: read the README and git log, say where it stands, change nothing). Set `TIMELINE_AGENT` to run a different command.

Everyone else runs `visualogical` to open the window and runs it again to tuck it away.

## Install

macOS only. You need:

- the Xcode command line tools, for `swiftc`, `git` and `python3` (`xcode-select --install`)
- `ffmpeg`, for clip thumbnails (`brew install ffmpeg`); pictures use the built-in `sips`

```sh
git clone https://github.com/DareDev256/rex-media-timeline.git
cd rex-media-timeline
sh mac/build.sh                     # builds ~/Applications/Visualogical.app
./timeline                          # starts the local server and opens the window
```

Optional, so `visualogical` works from any folder (and so `rex.lua` finds it):

```sh
mkdir -p ~/.local/bin && ln -s "$PWD/timeline" ~/.local/bin/visualogical
```

`~/.local/bin` needs to be on your `PATH`. The launcher rebuilds the app by itself when a Swift file is newer than the build.

**Rex users:** add one line to `~/.config/rex/init.lua`, with the path to your checkout and the keys you want:

```lua
dofile("/path/to/your/checkout/rex.lua").setup{ timeline_key = "ctrl+a>y", showcase_key = "ctrl+a>shift+y" }
```

**Start at login (optional).** This keeps the window ready and lets it open over Rex the first time Rex comes forward each day (a day starts at 5 am; turn it off in Settings):

```sh
sed "s|__TIMELINE__|$PWD/timeline|" mac/login-agent.plist > ~/Library/LaunchAgents/local.visualogical.login.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.visualogical.login.plist
```

To turn it off: `launchctl bootout gui/$(id -u)/local.visualogical.login`, then delete that plist.

### Commands

| Command | What it does |
|---|---|
| `visualogical` | Open the window, or tuck it away if it is open |
| `visualogical showcase` | The film-safe window: only the projects in `showcase.txt` |
| `visualogical made week --json` | What was made, as text or JSON |
| `visualogical chrome` | The same page in your default browser |
| `visualogical url` | Print the address (`http://127.0.0.1:47831/`) |
| `visualogical stop` | Stop the local servers |

### Settings you can change

- `WORK_ROOT`: the folder to scan. Default `~/Projects`.
- `WORK_DAYS`: days of history. Default 30, or what you picked in Settings.
- `WORK_CACHE`: where thumbnails and the saved scan go. Default `~/Library/Caches/work-timeline`. Leave it there if you use Resume with Rex: `rex.lua` reads the hand-off from the default.
- `TIMELINE_AGENT`: the command Resume runs. Default `claude`.
- `REX_CLI`: the path to Rex's command line tool, if it is not on your `PATH`.
- `~/.config/work-timeline/showcase.txt`: one project folder name per line for the showcase; `#` starts a comment.

The environment variables are read when the server starts. Run `visualogical stop` and open it again after changing one.

## Privacy

- **It stays on your Mac.** The server listens on `127.0.0.1` only. Visualogical makes no network requests of its own: the page asks only its own local server, and the Mac window loads only `127.0.0.1` and hands any other link to your browser. A local HTML page you open from a project loads whatever that page itself links to.
- **It reads; it writes only its own files.** Thumbnails and the saved scan go to `~/Library/Caches/work-timeline` (readable only by you), the history length to `~/.config/work-timeline/days`, the window's settings to the macOS preferences for `local.visualogical.app`, the page's own choices (view, open folders) to the window's local storage, and a log to `~/Library/Logs`.
- **It never writes to a drive.** Reading a drive runs only while the window keeps asking (every 2.5 seconds); it stops by itself 25 seconds after the window closes, and Stop ends it and any thumbnail job at once.
- **It has a deny list.** Only drives under `/Volumes` and folders inside your home folder can be opened, and never a path that passes through `Library`, `.ssh`, `.aws`, `.gnupg`, `.config`, `.secrets`, `.kube`, `.docker`, `.netrc`, `.gitconfig` or `Keychains`, or anything under `/System`, `/private`, `/etc`, `/usr`, `/bin`, `/sbin` or `/var`. The project scan skips hidden folders and folders named `private`, `secrets`, `vault` or `nsfw`, plus build output, `node_modules`, frames, thumbnails, sprites, tiles, textures and test fixtures.
- **It serves only what it listed.** Files are fetched by an id from the scan, and every request checks again that the file sits inside the scanned folder or the open drive and opens it without following links swapped in afterwards.

There is no login. Read [SECURITY.md](SECURITY.md) before running it on a Mac you share.

## How a drive scan works

1. **Pick.** The drive button lists mounted volumes, leaving out the startup disk, Recovery, Time Machine and volumes with no free space. Or choose any folder in your home folder from the Mac window.
2. **Check.** The server resolves the real path and refuses anything outside `/Volumes` and your home folder or on the deny list.
3. **Walk.** A background thread walks the tree and reads only names, sizes and dates. It skips hidden files, app and library bundles (`.app`, `.photoslibrary`, `.fcpbundle`, `.lrdata` and similar), `$RECYCLE.BIN`, `System Volume Information`, `node_modules` and `Backups.backupdb`, and keeps pictures and clips of 30 KB or more (including camera formats such as `.mxf`, `.mts`, `.dng`, `.arw`, `.cr3`, `.nef` and `.raf`).
4. **Group.** Files are grouped by folder and by the day they were last modified, which for a camera card is the shoot day. The newest 90 days with files are shown, up to 48 files per folder per day.
5. **Show.** The page checks progress every 2.5 seconds and offers Show new when more turns up. Thumbnails are made on demand, three at a time, with `sips` for pictures and `ffmpeg` for clips (one frame at 0.3 s), into the cache on your Mac. Clips play on hover when they are `.mp4`, `.mov` or `.m4v` under 300 MB, or when the camera left a proxy.
6. **Stop.** Press Stop or pick another folder and the walk ends at once, along with any running thumbnail job. Close the window and it ends within 25 seconds.

## Limits

- **Mac only.** The window uses AppKit, WebKit and FSEvents, and thumbnails use `sips`. The page also runs in a browser on the same Mac (`visualogical chrome`), without the orb, the trays or the folder picker.
- **One folder layout.** It expects `<root>/<category>/<project>`. The new-pictures tray always watches `~/Projects`, whatever `WORK_ROOT` says.
- **Rex adds the orb.** Without Rex there is no orb and no tray: the window is opened and closed from the command.
- **Not signed with a developer ID.** Built from source on your Mac it opens normally. A copy downloaded or moved from another Mac is quarantined by macOS: open it the first time with right-click, Open, or with Open Anyway in System Settings, Privacy and Security.
- **Working names.** It started as work-timeline, then Dailies, then Rexline. The config and cache folders and the `timeline` script still carry the first name.
- **No login on the local server.** Anything that can reach `127.0.0.1` on your Mac while it runs can read what it lists. See [SECURITY.md](SECURITY.md).

## Contributing

It was built for one person's real use and is shared as it is; [SUPPORT.md](SUPPORT.md) says what to expect. Small, focused pull requests are welcome.

- Keep it free of dependencies: standard library Python, plain JavaScript, Swift with AppKit and WebKit.
- Keep it local: no network requests.
- Try it on sample folders without touching your own setup:

  ```sh
  PORT=47851 WORK_ROOT=/path/to/sample WORK_CACHE=/tmp/visualogical-cache python3 serve.py
  ```

  then open `http://127.0.0.1:47851/`.
- Run what CI runs before you send it:

  ```sh
  swiftc -typecheck mac/main.swift mac/orb.swift
  python3 -m py_compile *.py
  for f in web/*.js scripts/*.mjs; do node --check "$f"; done
  bash -n timeline && sh -n mac/build.sh
  plutil -lint mac/login-agent.plist
  ```

## Thanks

- [Superlogical](https://www.superlogical.com): the name Visualogical comes from theirs.
- [Rex](https://www.superlogical.com/rex): the terminal it lives beside. `rex.lua` uses its [Lua API](https://www.superlogical.com/rex/docs/reference/lua) (`rex.bind`, `rex.action`, `rex.exec`, `rex.client.queue`), and Open in Rex and Resume use its `rex` command line tool.
- [FFmpeg](https://ffmpeg.org): makes the clip thumbnails.
- [Git](https://git-scm.com): the commits on each stack come from `git log`.
- [Python's `http.server`](https://docs.python.org/3/library/http.server.html): the local server, standard library only.
- Apple's [AppKit](https://developer.apple.com/documentation/appkit) and [WebKit](https://developer.apple.com/documentation/webkit): the floating window and the page inside it.
- Apple's [File System Events](https://developer.apple.com/documentation/coreservices/file_system_events) and [Quick Look Thumbnailing](https://developer.apple.com/documentation/quicklookthumbnailing): the new-pictures tray. Apple's `sips` makes the picture thumbnails.

MIT licensed. See [LICENSE](LICENSE).
