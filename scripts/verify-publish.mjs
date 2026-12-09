#!/usr/bin/env node
// Publish gate. Run before AND after the first commit: check 3 only does real work once history exists.
// Every check reads the artifact (the files, the index, the history) rather than trusting that an edit took.
//
// Needs tmp-scrub/denylist.txt (gitignored, never committed): one term per line, matched case-blind as a
// substring of every file; a line that starts with "re:" is a case-blind regular expression instead.
// Optional tmp-scrub/allow.txt: lines of "path|exact text" (path "*" means any file). That exact text is
// allowed in that file and in the history, for example the copyright line. Exits non-zero on any failure.

import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execSync } from "node:child_process";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const DENY = join(ROOT, "tmp-scrub", "denylist.txt");
const ALLOW = join(ROOT, "tmp-scrub", "allow.txt");
// Paths that must never be tracked: secrets, deploy state, and what the private original kept but this repo drops.
const FORBIDDEN = [".env", ".env.local", ".env.production", ".vercel", "tmp-scrub", "docs/video", "docs/mockups", "demo.py", "now.py", "posts.txt"];

let failed = 0;
const fail = (m) => { console.error(`FAIL  ${m}`); failed++; };
const pass = (m) => console.log(`ok    ${m}`);
const run = (cmd, max = 1 << 20) => execSync(cmd, { cwd: ROOT, encoding: "utf8", maxBuffer: max });

const hasGit = existsSync(join(ROOT, ".git"));
if (!hasGit) console.log("note  no .git yet: running pre-init checks over the working tree");

// Tracked (or staged) files if git exists; otherwise every file on disk outside .git and tmp-scrub.
function candidates() {
  if (hasGit) return run("git ls-files").split("\n").filter(Boolean);
  return run("find . -type f -not -path './.git/*' -not -path './tmp-scrub/*' -not -path './node_modules/*'")
    .split("\n").filter(Boolean).map((p) => p.replace(/^\.\//, ""));
}
const files = candidates();

// Every file is read. Text is any file with no NUL byte in its first 8 KB; binaries are still searched for plain terms.
const bodies = files.map((f) => {
  let buf;
  try { buf = readFileSync(join(ROOT, f)); } catch { return null; }
  const binary = buf.subarray(0, 8192).includes(0);
  return { f, binary, text: buf.toString(binary ? "latin1" : "utf8") };
}).filter(Boolean);
const texts = bodies.filter((b) => !b.binary);

// ---- allow list -----------------------------------------------------------
const allow = existsSync(ALLOW)
  ? readFileSync(ALLOW, "utf8").split("\n").map((s) => s.trim()).filter(Boolean).map((line) => {
      const at = line.indexOf("|");
      return { path: line.slice(0, at), text: line.slice(at + 1) };
    }).filter((a) => a.path && a.text)
  : [];
const allowed = (f, body) => allow.filter((a) => a.path === "*" || a.path === f).reduce((s, a) => s.split(a.text).join(" "), body);

// ---- 1. Pattern sweep -----------------------------------------------------
let patternHits = 0;
for (const { f, text } of texts) {
  const body = allowed(f, text);
  const mail = body.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g);
  const phone = body.match(/\b\d{3}[-.]\d{3}[-.]\d{4}\b/g);
  if (mail) { fail(`${f}: email ${[...new Set(mail)].join(", ")}`); patternHits++; }
  if (phone) { fail(`${f}: phone ${[...new Set(phone)].join(", ")}`); patternHits++; }
}
if (!patternHits) pass(`no emails or phone numbers in ${texts.length} text files`);

// ---- 2. Denylist sweep ----------------------------------------------------
let terms = [];
const plain = [], patterns = [];
if (!existsSync(DENY)) {
  fail("tmp-scrub/denylist.txt is missing: generate it before publishing");
} else {
  terms = readFileSync(DENY, "utf8").split("\n").map((s) => s.trim()).filter((s) => s && !s.startsWith("#"));
  for (const t of terms) {
    if (t.startsWith("re:")) patterns.push({ t, re: new RegExp(t.slice(3), "i") });
    else plain.push(t.toLowerCase());
  }
  let hits = 0;
  for (const { f, binary, text } of bodies) {
    const body = allowed(f, text).toLowerCase();
    for (const t of plain) if (body.includes(t)) { fail(`${f}: denylist term "${t}"`); hits++; }
    if (!binary) for (const { t, re } of patterns) if (re.test(body)) { fail(`${f}: denylist pattern ${t}`); hits++; }
  }
  if (!hits) pass(`no denylist terms in ${bodies.length} files, ${texts.length} text and ${bodies.length - texts.length} binary (${plain.length} terms, ${patterns.length} patterns)`);
}

// ---- 3. History sweep -----------------------------------------------------
// The check that tells a clean tree from a clean repo. --format=fuller includes author AND committer.
if (hasGit && terms.length) {
  let log = "";
  try { log = run("git log -p --all --format=fuller", 1 << 28); } catch { /* no commits yet */ }
  if (!log) {
    console.log("note  no commits yet: history check deferred, RE-RUN after committing");
  } else {
    const body = allowed("*", allow.reduce((s, a) => s.split(a.text).join(" "), log)).toLowerCase();
    let hits = 0;
    for (const t of plain) if (body.includes(t)) { fail(`git history contains "${t}"`); hits++; }
    for (const { t, re } of patterns) if (re.test(body)) { fail(`git history matches ${t}`); hits++; }
    if (!hits) pass("git history (diffs, messages, author and committer) contains no denylist terms");
  }
}

// ---- 4. Forbidden paths ---------------------------------------------------
{
  let hits = 0;
  for (const bad of FORBIDDEN) {
    if (files.some((f) => f === bad || f.startsWith(`${bad}/`) || f.endsWith(`/${bad}`))) { fail(`${bad} is ${hasGit ? "tracked" : "present"}`); hits++; }
  }
  if (!hits) pass(`no forbidden paths ${hasGit ? "tracked" : "present"}`);
}

// ---- 5. Scrub scratch is untracked and ignored ----------------------------
if (hasGit) {
  if (files.some((f) => f.startsWith("tmp-scrub/"))) fail("tmp-scrub/ is TRACKED: it holds the denylist");
  else pass("tmp-scrub/ is untracked");
}
{
  const ignore = existsSync(join(ROOT, ".gitignore")) ? readFileSync(join(ROOT, ".gitignore"), "utf8") : "";
  if (/^\/?tmp-scrub\/?$/m.test(ignore)) pass("tmp-scrub/ is in .gitignore");
  else fail("tmp-scrub/ is not in .gitignore");
}

console.log(
  failed
    ? `\n${failed} failure(s). Do not publish.`
    : hasGit
      ? "\nAll checks passed."
      : "\nPre-init checks passed. Run again after `git init` and again after the first commit.",
);
process.exit(failed ? 1 : 0);
