#!/usr/bin/env node
// The repository's name lives here and nowhere else. Change REPO_NAME, then run:
//   node scripts/set-name.mjs [github-owner]
// It rewrites this repository's own github.com/<owner>/<repo> links (clone URL, CI badge; the first such link in
// README.md says which one is ours) and the "cd <repo>" line in the docs. Links to other repositories are left alone.
// The owner comes from the argument, else from the git remote "origin", else stays as it is.
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execSync } from "node:child_process";

const REPO_NAME = "rex-media-timeline";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const DOCS = ["README.md", "SUPPORT.md", "SECURITY.md"];
const LINK = /github\.com\/([A-Za-z0-9-]+)\/([A-Za-z0-9._-]+?)(?=\.git\b|[/)"'\s#?]|$)/g;

if (!/^[A-Za-z0-9._-]+$/.test(REPO_NAME)) { console.error(`set-name: "${REPO_NAME}" is not a valid repository name`); process.exit(1); }

function remoteOwner() {
  try {
    const url = execSync("git remote get-url origin", { cwd: ROOT, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
    return url.match(/github\.com[/:]([A-Za-z0-9-]+)\//)?.[1] ?? null;
  } catch { return null; }
}

const readme = readFileSync(join(ROOT, "README.md"), "utf8");
const first = [...readme.matchAll(LINK)][0];
if (!first) { console.error("set-name: README.md has no github.com/<owner>/<repo> link to rewrite; refusing to guess"); process.exit(1); }
const [, oldOwner, oldName] = first;
const owner = process.argv[2] || remoteOwner() || oldOwner;
if (!/^[A-Za-z0-9-]+$/.test(owner)) { console.error(`set-name: "${owner}" is not a valid GitHub owner`); process.exit(1); }

let changed = 0;
for (const doc of DOCS) {
  const path = join(ROOT, doc);
  if (!existsSync(path)) continue;
  const before = readFileSync(path, "utf8");
  const after = before
    .replace(LINK, (link, o, name) => (o === oldOwner && name === oldName ? `github.com/${owner}/${REPO_NAME}` : link))
    .replace(new RegExp(`^cd ${oldName.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`, "gm"), `cd ${REPO_NAME}`);
  if (after !== before) { writeFileSync(path, after); changed++; console.log(`${doc}: now github.com/${owner}/${REPO_NAME}`); }
}
console.log(changed ? `set-name: ${changed} file(s) updated` : `set-name: already github.com/${owner}/${REPO_NAME}, nothing to change`);
