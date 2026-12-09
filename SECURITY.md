# Security

## Trust model

Visualogical is a single-user tool for your own Mac. It trusts the person logged in and the programs they run. It does not try to protect your files from anything that already runs on the same Mac.

What it does to stay contained:

- **Local only.** The server (`serve.py`) binds to `127.0.0.1`, port 47831, and 47832 for the showcase. It refuses any request whose `Host` is not `127.0.0.1` or `localhost`, and any browser request marked cross-site, so a web page you visit cannot read it or drive it.
- **A token for every action.** Anything that changes state or starts something (open, reveal in Finder, copy a path, resume in Rex, start or stop a drive scan, change the history length) is a POST that must carry a random token made when the server starts.
- **Serves only what it listed.** Files are requested by an id from the scan. Each request resolves the real path again, checks that it sits inside the scanned folder (and outside its skipped folders) or inside the drive being shown, and opens every path component with `O_NOFOLLOW`, so a link swapped in after the scan is not followed.
- **Read only on drives.** A drive or folder is walked and read, never written. Thumbnails go to `~/Library/Caches/work-timeline`, created readable only by you. The walk runs only while the window keeps asking and stops when it does not.
- **A deny list for folders.** Only drives under `/Volumes` and folders in your home folder can be opened; paths through `Library`, `.ssh`, `.aws`, `.gnupg`, `.config`, `.secrets`, `.kube`, `.docker` or `Keychains`, and system folders, are refused.
- **Local pages are sandboxed.** HTML pages from your projects are served with `Content-Security-Policy: sandbox allow-scripts allow-popups`, so they cannot reach the app's own pages or its token.
- **The showcase server answers less.** It refuses drive, token, open and copy requests and strips file names, commit messages and summaries.

## What it is not designed for

- **Shared Macs.** Reading has no login. While the server runs, any account or program on the Mac that can connect to `127.0.0.1:47831` can list and download the pictures and clips it found. Do not run it where other people have accounts you do not trust.
- **Being exposed.** Do not put it behind a proxy, a tunnel, port forwarding or a reverse proxy. It was never meant to be reached from another machine.
- **Untrusted folders.** It reads file names, READMEs and commit messages from your own projects and shows them. Pointing it at folders from someone you do not trust is outside what it was built for. The Resume button sends a fixed prompt and never passes repository text to the agent as instructions, but the agent it starts still reads that repository.
- **Malware already on your Mac.** A process running as you can already read your files; Visualogical does not change that.

The app is ad-hoc signed when you build it and has no developer ID or notarization.

## Reporting a problem

If this repository has GitHub's private vulnerability reporting turned on, use it (Security tab, Report a vulnerability). Otherwise open an issue that says you found a security problem, without the details, and ask for a private way to send them.
