#!/usr/bin/env python3
"""NearNext privacy scanner: run it before every commit and every push.

It looks for things that must never be published or committed:

* client data files (.csv, .ics, spreadsheets, databases) and secrets files
* street addresses with a house number that are not on privacy/approved-locations.txt
* email addresses (GitHub and Anthropic "noreply" addresses are allowed) and phone numbers
* residential access instructions (how to get into a home, where to find a key)
* wording about personal service platforms or animal care
* links to Claude sessions, projects or chats
* any term on your private denylist, which lives outside Git (see PRIVACY.md)

It also checks commit metadata before a push: author and committer emails, and commit messages.

Usage
  python3 privacy/scan.py                    every tracked and untracked (not ignored) file
  python3 privacy/scan.py --staged           what is about to be committed (pre-commit hook)
  python3 privacy/scan.py --pre-push NAME URL  what is about to be pushed (pre-push hook, reads stdin).
                                             Only commits the destination at URL already has are skipped.
  python3 privacy/scan.py --commits RANGE    commits in RANGE, e.g. origin/main..HEAD, or HEAD for all
  python3 privacy/scan.py --hash "Some Name" print a denylist line for a name without storing it in plain text
  --ci                                       no local denylist needed; findings are redacted in logs

Exit code 0 means clean; 1 means something must be fixed first.
No third-party packages: Python 3.9+ standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Rules. Patterns are written so this file never matches itself (e.g. "doo[r]man").
# ---------------------------------------------------------------------------

DATA_EXTENSIONS = {
    ".csv", ".tsv", ".ics", ".vcf", ".xlsx", ".xls", ".xlsm", ".numbers", ".ods",
    ".db", ".sqlite", ".sqlite3", ".parquet", ".pkl", ".pickle",
}
SECRET_NAMES = re.compile(r"(^|/)(secrets\.toml|\.env(\..+)?|credentials\.json|token\.json)$", re.I)

ALLOWED_EMAILS = re.compile(
    r"^(?:[A-Za-z0-9]+\+)?[A-Za-z0-9-]+@users\.noreply\.github\.com$|^noreply@(?:anthropic|github)\.com$", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w-])(?:\+?1[-. ])?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?![\w-])")
CLAUDE_LINK = re.compile(r"claude\.ai/(?:code/)?(?:session_|project/|chat/|share/|projects?/)", re.I)

_SUFFIX = (r"(?:St|Street|Ave|Avenue|Pl|Place|Rd|Road|Blvd|Boulevard|Pkwy|Parkway|Dr|Drive|Ln|Lane|"
           r"Ter|Terrace|Ct|Court|Sq|Square|Hwy|Highway|Plz|Plaza|Way)")
ADDRESS = re.compile(
    r"(?<![\w:./-])\d{1,5}(?:-\d{1,3})?\s+"                    # house number, Queens style allowed
    r"(?:(?:[NSEW]|North|South|East|West)\.?\s+)?"              # E / West ...
    r"(?:[A-Za-z0-9'.]+\s+){0,3}?"                              # street name, up to 3 words
    + _SUFFIX + r"\b\.?", re.I)

RULES: list[tuple[str, re.Pattern, str]] = [
    ("access-instruction", re.compile(
        r"\bdoo[r]m[ae]n\b|\bconcierg[e]\b|\bfront\s+des[k]\b|\block\s?bo[x]|\bkey\s?fo[b]s?\b|\bkey\s?saf[e]\b"
        r"|\bspare\s+key[s]?\b|\bkeys?\s+(?:with|under|behind|left|hidden)\b|\bunder\s+the\s+ma[t]\b"
        r"|\b(?:door|gate|entry|access|alarm|buzzer|keypad|garage|building|lobby)\s*(?:code|combo|combination|pin)s?\b",
        re.I), "Access instructions (codes, keys, front-desk staff) must never be stored in Git."),
    ("personal-service", re.compile(
        r"\bro[v]er\b|\bwag!|\bpe[t]s?\b|\bdo[g]s?\b|\bca[t]s?\b(?!-file)|\bpupp(?:y|ies)\b|\bkitt(?:en|ens|y)\b"
        r"|\bleas[h](?:es)?\b|\bkenne[l]s?\b|\blitte[r]\b|\bsitt(?:er|ers|ing)\b|\bdrop-?in(?:s)?\b"
        r"|\bgroom(?:er|ers|ing)\b|\bvet\b", re.I),
        "Present NearNext as a general client scheduling app: no service-platform or animal-care wording."),
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def git(*args: str, binary: bool = False, check: bool = True):
    out = subprocess.run(["git", *args], capture_output=True, check=check)
    return out.stdout if binary else out.stdout.decode("utf-8", "replace")


def repo_root() -> Path:
    return Path(git("rev-parse", "--show-toplevel").strip())


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def denylist_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(normalize(text).encode()).hexdigest()


def _norm_address(text: str) -> str:
    t = normalize(text)
    for long, short in (("street", "st"), ("avenue", "ave"), ("place", "pl"), ("parkway", "pkwy"),
                        ("east", "e"), ("west", "w"), ("road", "rd"), ("boulevard", "blvd")):
        t = re.sub(rf"\b{long}\b", short, t)
    return t


class Policy:
    def __init__(self, root: Path, ci: bool):
        self.root, self.ci = root, ci
        try:
            cfg = json.loads((root / "privacy" / "policy.json").read_text())
        except (OSError, ValueError):
            cfg = {}
        self.public = str(cfg.get("visibility", "public")).lower() == "public"  # unknown = strictest
        approved = root / "privacy" / "approved-locations.txt"
        self.approved = set()
        if approved.exists():
            for line in approved.read_text().splitlines():
                line = line.split("#", 1)[0].strip()
                if line:
                    self.approved.add(_norm_address(line))
        self.deny_plain: list[str] = []
        self.deny_hashes: set[str] = set()
        self.denylist_path = Path(os.environ.get("NEARNEXT_DENYLIST",
                                                 Path.home() / ".config" / "nearnext" / "denylist.txt"))
        if self.denylist_path.exists():
            for line in self.denylist_path.read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("sha256:"):
                    self.deny_hashes.add(line.lower())
                else:
                    self.deny_plain.append(normalize(line))


class Report:
    def __init__(self, redact: bool):
        self.redact = redact
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def add(self, where: str, rule: str, detail: str, excerpt: str = "", warn: bool = False):
        shown = "" if (self.redact or not excerpt) else f"  «{excerpt.strip()[:80]}»"
        (self.warnings if warn else self.errors).append(f"{where}: [{rule}] {detail}{shown}")


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------


def check_path(path: str, report: Report, label: str):
    suffix = Path(path).suffix.lower()
    if suffix in DATA_EXTENSIONS:
        report.add(label, "data-file", f"{suffix} files can hold client data and must stay outside Git.")
    if SECRET_NAMES.search(path):
        report.add(label, "secrets-file", "Secrets files must stay outside Git.")


def _ngrams(tokens: list[str], max_n: int = 5):
    for n in range(1, max_n + 1):
        for i in range(len(tokens) - n + 1):
            yield " ".join(tokens[i:i + n])


def check_text(text: str, policy: Policy, report: Report, label: str, is_message: bool = False):
    for lineno, line in enumerate(text.splitlines(), 1):
        where = f"{label}:{lineno}"
        for m in EMAIL.finditer(line):
            if not ALLOWED_EMAILS.match(m.group(0)):
                report.add(where, "email", "Email address found.", m.group(0))
        for m in PHONE.finditer(line):
            report.add(where, "phone", "Phone number found.", m.group(0))
        if CLAUDE_LINK.search(line):
            report.add(where, "claude-link", "Link to a Claude session, project or chat.", line)
        for m in ADDRESS.finditer(line):
            if _norm_address(m.group(0)) not in policy.approved:
                report.add(where, "address", "Street address not on privacy/approved-locations.txt.", m.group(0))
        for rule, pattern, detail in RULES:
            m = pattern.search(line)
            if m:
                report.add(where, rule, detail, m.group(0))
        if policy.deny_plain or policy.deny_hashes:
            norm = normalize(line)
            padded = f" {norm} "
            hit = any(term and f" {term} " in padded for term in policy.deny_plain)
            if not hit and policy.deny_hashes:
                hit = any(denylist_hash(g) in policy.deny_hashes for g in _ngrams(norm.split()))
            if hit:
                report.add(where, "denylist", "A term from your private denylist.")  # never echoed


def check_blob(path: str, data: bytes, policy: Policy, report: Report, label: str):
    check_path(path, report, label)
    if b"\0" in data[:8192]:
        return  # binary (images); nothing readable to scan
    check_text(data.decode("utf-8", "replace"), policy, report, label)


def check_commit(sha: str, policy: Policy, report: Report):
    short = sha[:8]
    meta = git("show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", sha)
    an, ae, cn, ce, body = (meta.split("\0") + ["", "", "", "", ""])[:5]
    for who, email in (("author", ae), ("committer", ce)):
        if not ALLOWED_EMAILS.match(email.strip()):
            report.add(f"commit {short}", "commit-email",
                       f"{who} email is not a noreply address (see PRIVACY.md).", email,
                       warn=not policy.public)
    check_text(body, policy, report, f"commit {short} message", is_message=True)
    files = git("diff-tree", "--no-commit-id", "-r", "--root", "--name-only", "--diff-filter=ACMRT", "-z", sha)
    for path in filter(None, files.split("\0")):
        data = git("show", f"{sha}:{path}", binary=True, check=False)
        check_blob(path, data, policy, report, f"commit {short} {path}")


def commits_in(rev_args: list[str], exclude: set[str] | frozenset = frozenset()) -> list[str]:
    """Commits reachable from rev_args, oldest first, leaving out anything reachable from `exclude`."""
    stdin = "".join(f"^{sha}\n" for sha in sorted(exclude))
    out = subprocess.run(["git", "rev-list", "--reverse", *rev_args, "--stdin"], input=stdin.encode(),
                         capture_output=True, check=True)
    return [c for c in out.stdout.decode().split() if c]


ZERO = re.compile(r"^0+$")


def destination_tips(url: str | None) -> set[str] | None:
    """Commit IDs at every ref of the push destination (branches, tags, pull refs), or None if unreadable.

    This asks the destination itself, so other remotes, bundles and stale remote-tracking refs never count
    as "already published".
    """
    if not url:
        return None
    try:
        out = subprocess.run(["git", "ls-remote", url], capture_output=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return {line.split("\t", 1)[0] for line in out.stdout.decode().splitlines() if "\t" in line}


def present_locally(shas: set[str]) -> set[str]:
    """The subset of `shas` that name commits in this repository (others can't be used for exclusion)."""
    shas = {s for s in shas if s and not ZERO.match(s)}
    if not shas:
        return set()
    order = sorted(shas)
    out = subprocess.run(["git", "cat-file", "--batch-check"], capture_output=True,
                         input="".join(f"{s}^{{commit}}\n" for s in order).encode())
    lines = out.stdout.decode().splitlines()
    return {sha for sha, line in zip(order, lines) if not line.endswith("missing")}


def is_ancestor(commit: str, tips: set[str]) -> bool:
    return any(subprocess.run(["git", "merge-base", "--is-ancestor", commit, tip],
                              capture_output=True).returncode == 0 for tip in tips)


def commits_for_push(stdin_text: str, url: str | None, report: "Report") -> list[str]:
    """Pick the commits a push would add to its destination, so they can be scanned.

    Fails closed: if the destination can't be read, every commit being pushed is scanned (full history),
    and if a ref update would add a commit the destination doesn't have while selecting nothing to scan,
    the push is refused instead of passing with zero commits scanned.
    """
    updates = []
    for line in stdin_text.splitlines():
        parts = line.split()
        if len(parts) != 4:
            if line.strip():
                report.add("push", "pre-push-input", "Unexpected pre-push input; refusing to guess.", line)
            continue
        local_ref, local_sha, remote_ref, remote_sha = parts
        if ZERO.match(local_sha):
            continue  # a branch or tag deletion sends no commits
        updates.append((local_ref, local_sha, remote_ref, remote_sha))
    if not updates:
        return []

    tips = destination_tips(url)
    if tips is None:
        report.warnings.append(
            f"push: couldn't list the destination ({url or 'no URL given'}); scanning every commit being pushed.")
        tips = set()
    tips |= {u[3] for u in updates}  # what git itself says the destination ref points at
    known = present_locally(tips)

    selected: list[str] = []
    for local_ref, local_sha, remote_ref, _ in updates:
        try:
            new = commits_in([local_sha], exclude=known)
        except subprocess.CalledProcessError:
            report.add(f"push {remote_ref}", "zero-scan", "Couldn't list the commits being pushed; refusing to push.")
            continue
        if not new and not is_ancestor(local_sha, known):
            report.add(f"push {remote_ref}", "zero-scan",
                       "No commits were selected for scanning, but the destination doesn't have this commit. "
                       "Refusing to push unverified commits.")
        selected += new
    return selected


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="NearNext privacy scanner")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true")
    mode.add_argument("--pre-push", action="store_true")
    mode.add_argument("--commits", metavar="RANGE")
    mode.add_argument("--hash", metavar="TEXT")
    ap.add_argument("--ci", action="store_true")
    ap.add_argument("hook_args", nargs="*", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    if args.hash is not None:
        print(denylist_hash(args.hash))
        return 0

    root = repo_root()
    os.chdir(root)
    policy = Policy(root, args.ci)
    report = Report(redact=args.ci)

    has_denylist = bool(policy.deny_plain or policy.deny_hashes)
    if not args.ci and not has_denylist:
        msg = f"No private denylist at {policy.denylist_path} (see PRIVACY.md)."
        if policy.public and (args.pre_push or args.staged) and os.environ.get("NEARNEXT_ALLOW_NO_DENYLIST") != "1":
            report.add("setup", "denylist-missing", msg + " Required before committing or pushing to a public repo.")
        else:
            report.warnings.append("setup: " + msg)

    scanned = 0
    if args.staged:
        names = git("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")
        for path in filter(None, names.split("\0")):
            check_blob(path, git("show", f":{path}", binary=True), policy, report, path)
            scanned += 1
    elif args.pre_push or args.commits:
        shas: list[str] = []
        if args.pre_push:
            # git runs the hook as: pre-push <remote name> <remote URL>; a push straight to a URL repeats it.
            url = args.hook_args[1] if len(args.hook_args) > 1 else (args.hook_args[0] if args.hook_args else None)
            shas = commits_for_push(sys.stdin.read(), url, report)
        else:
            shas = commits_in([args.commits])
        seen = set()
        for sha in shas:
            if sha not in seen:
                seen.add(sha)
                check_commit(sha, policy, report)
        scanned = len(seen)
    else:
        names = git("ls-files", "-co", "--exclude-standard", "-z")
        for path in filter(None, names.split("\0")):
            p = root / path
            if p.is_file():
                check_blob(path, p.read_bytes(), policy, report, path)
                scanned += 1

    for w in report.warnings:
        print("warning:", w, file=sys.stderr)
    kind = "commits" if (args.pre_push or args.commits) else "files"
    visibility = "public" if policy.public else "private"
    if report.errors:
        print(f"\nPRIVACY CHECK FAILED ({visibility} repo, {scanned} {kind} scanned): "
              f"{len(report.errors)} finding(s)", file=sys.stderr)
        for e in report.errors:
            print("  " + e, file=sys.stderr)
        print("\nFix these before committing or pushing. See PRIVACY.md.", file=sys.stderr)
        return 1
    print(f"Privacy check passed ({visibility} repo, {scanned} {kind} scanned).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
