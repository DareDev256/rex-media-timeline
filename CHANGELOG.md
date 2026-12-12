# Changelog

## 0.2.0 (unreleased)

- **Renders view** (R): finished work worth a look, one flat grid per day, newest first, filtered by Images, Videos, PDFs or Pages. A rule set (`worth()` in `collect.py`) leaves out drafts: draft-named folders, contact sheets and frames, poster frames, numbered runs (shown as one tile with "+N"), older versions of a video or PDF, files under the size floor, and a per-project and per-day cap. The bottom of the view says what each rule left out. Your own folder names go in `~/.config/work-timeline/renders-skip.txt`.
- PDFs: Quick Look thumbnails, a preview in the large view, and an Open button (`/launch`).
- `visualogical renders [image|video|pdf|page] [today|yesterday|week|"Dec 6"]` prints the list and opens the window on it; `--no-open` prints only. `visualogical made --renders [--kind K] [--json]` is the same list for an agent.
- **Session chips** in Renders: one chip per agent session that wrote, printed or named a render (read from Claude Code's local transcripts in `~/.claude/projects`, last 3 days, nothing leaves the Mac). `visualogical renders --session <id>` opens on one; Claude Code's `$CLAUDE_CODE_SESSION_ID` is that id.
- **Phone view**: `visualogical remote on` serves the same pages, read only, on the Tailscale address only (port 47833). Each request is checked with `tailscale whois`: only devices of the same Tailscale user as this Mac are answered; every write, open and token route is refused. `visualogical remote` prints the address, `remote off` stops it.
- **More folders**: list extra folders in `~/.config/work-timeline/roots.txt` (one per line, `~` allowed); each folder's children are read as projects, so work saved outside the projects folder shows up. Videos inside `tests/`, `examples/`, `samples/` or `probes/` folders are kept in Renders (finished cuts often land there); images in those folders stay hidden.
- Tests: `python3 -m unittest discover tests`.

## 0.1.0 (unreleased)

First public version.

- Day timeline of the pictures, clips, local pages and git commits in `~/Projects` (or `WORK_ROOT`): Canvas, Wall, Tracks, Day and Scroll views.
- Read-only drive and folder view, stacked by shoot day, with Stop and proxy playback.
- Film-safe showcase mode and `visualogical made` for text or JSON.
- Floating Mac window with an app icon, a menu bar icon and a global hotkey (Control Option V); it opens at about two thirds of the screen and remembers its size, place and view; optional Rex orb, keys and Resume through `rex.lua`.
- Optional login agent template with a neutral label.
