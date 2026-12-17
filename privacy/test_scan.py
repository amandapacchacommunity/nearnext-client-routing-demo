"""Regression tests for the pre-push privacy check. Run with:  python3 privacy/test_scan.py

Each test builds throwaway Git repositories in a temporary folder and pushes through the real
pre-push hook, so it checks exactly what runs on your computer. Needs only git and Python.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent          # .../privacy
sys.path.insert(0, str(HERE))
import scan  # noqa: E402

# Content the scanner must block, built in pieces so this file itself stays clean.
FLAGGED = "Call " + "212" + "-555-" + "0147" + " before arriving"
CLEAN = "Consultation notes for a fictional business"
IDENTITY = ["-c", "user.name=Test", "-c", "user.email=1+test@users.noreply.github.com",
            "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false"]


class Sandbox:
    def __init__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="nearnext-scan-test-"))
        self.denylist = self.dir / "denylist.txt"
        self.denylist.write_text("# test denylist\nzzqx placeholder term\n")
        self.env = dict(os.environ, NEARNEXT_DENYLIST=str(self.denylist), GIT_TERMINAL_PROMPT="0")

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def git(self, cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *IDENTITY, *args], cwd=cwd, env=self.env, capture_output=True,
                              text=True, check=check)

    def bare(self, name: str) -> Path:
        path = self.dir / name
        self.git(self.dir, "init", "-q", "--bare", str(path))
        return path

    def work(self, name: str) -> Path:
        path = self.dir / name
        self.git(self.dir, "init", "-q", "-b", "main", str(path))
        shutil.copytree(HERE, path / "privacy", ignore=shutil.ignore_patterns("__pycache__", "test_*.py"))
        (path / "privacy" / "policy.json").write_text('{"visibility": "public"}\n')
        return path

    def commit(self, repo: Path, name: str, text: str, orphan: str | None = None) -> str:
        if orphan:
            self.git(repo, "checkout", "-q", "--orphan", orphan)
        (repo / name).write_text(text + "\n")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "--no-verify", "-m", f"Add {name}")
        return self.git(repo, "rev-parse", "HEAD").stdout.strip()

    def push(self, repo: Path, *args: str) -> subprocess.CompletedProcess:
        hooks = repo / "privacy" / "hooks"
        return self.git(repo, "-c", f"core.hooksPath={hooks}", "push", "-q", *args, check=False)

    def has_ref(self, bare: Path, ref: str) -> bool:
        return bool(self.git(bare, "for-each-ref", ref).stdout.strip())


def scanned(result: subprocess.CompletedProcess) -> int:
    m = re.search(r"(\d+) commits scanned", result.stderr)
    return int(m.group(1)) if m else -1


def blocked(result: subprocess.CompletedProcess) -> bool:
    return result.returncode != 0 and "PRIVACY CHECK FAILED" in result.stderr


# ---------------------------------------------------------------------------


def test_new_branch_scans_only_the_new_commits(sb: Sandbox):
    dest = sb.bare("dest.git")
    repo = sb.work("repo")
    sb.commit(repo, "base.md", CLEAN)
    assert sb.push(repo, str(dest), "main").returncode == 0
    sb.git(repo, "checkout", "-q", "-b", "feature")
    sb.commit(repo, "one.md", CLEAN)
    sb.commit(repo, "two.md", CLEAN)
    r = sb.push(repo, str(dest), "feature")
    assert r.returncode == 0 and scanned(r) == 2, r.stderr


def test_new_branch_with_flagged_commit_is_blocked(sb: Sandbox):
    dest = sb.bare("dest.git")
    repo = sb.work("repo")
    sb.commit(repo, "base.md", CLEAN)
    assert sb.push(repo, str(dest), "main").returncode == 0
    sb.git(repo, "checkout", "-q", "-b", "feature")
    sb.commit(repo, "note.md", FLAGGED)
    r = sb.push(repo, str(dest), "feature")
    assert blocked(r) and "[phone]" in r.stderr, r.stderr
    assert not sb.has_ref(dest, "refs/heads/feature")


def test_commit_on_another_remote_is_still_scanned(sb: Sandbox):
    """The old check skipped anything any remote had. Only the push destination counts now."""
    mirror, dest = sb.bare("mirror.git"), sb.bare("dest.git")
    repo = sb.work("repo")
    sb.commit(repo, "note.md", FLAGGED)
    sb.git(repo, "remote", "add", "mirror", str(mirror))
    sb.git(repo, "remote", "add", "dest", str(dest))
    sb.git(repo, "push", "-q", "--no-verify", "mirror", "main")  # mirror already has it (no hook)
    sb.git(repo, "fetch", "-q", "mirror")                         # so refs/remotes/mirror/main exists
    r = sb.push(repo, "dest", "main")
    assert blocked(r) and scanned(r) == 1, r.stderr
    assert not sb.has_ref(dest, "refs/heads/main")


def test_clone_from_bundle_is_scanned(sb: Sandbox):
    """A bundle clone's origin already "has" the commit; that must not skip the scan."""
    for text, should_pass in ((CLEAN, True), (FLAGGED, False)):
        src = sb.work(f"src-{should_pass}")
        sb.commit(src, "note.md", text)
        bundle = sb.dir / f"transfer-{should_pass}.bundle"
        sb.git(src, "bundle", "create", str(bundle), "main")
        clone = sb.dir / f"from-bundle-{should_pass}"
        sb.git(sb.dir, "clone", "-q", "-b", "main", str(bundle), str(clone))
        dest = sb.bare(f"dest-{should_pass}.git")
        starter = sb.work(f"starter-{should_pass}")
        sb.commit(starter, "README.md", "# starter")
        sb.git(starter, "push", "-q", "--no-verify", str(dest), "main")
        r = sb.push(clone, str(dest), "main:refs/heads/sanitized-demo")
        if should_pass:
            assert r.returncode == 0 and scanned(r) == 1, r.stderr
        else:
            assert blocked(r) and scanned(r) == 1, r.stderr
            assert not sb.has_ref(dest, "refs/heads/sanitized-demo")


def test_unrelated_history_is_scanned_in_full(sb: Sandbox):
    dest = sb.bare("dest.git")
    starter = sb.work("starter")
    sb.commit(starter, "README.md", "# starter")
    sb.git(starter, "push", "-q", "--no-verify", str(dest), "main")
    repo = sb.work("repo")
    sb.commit(repo, "a.md", CLEAN)
    sb.commit(repo, "b.md", CLEAN)
    r = sb.push(repo, str(dest), "main:refs/heads/unrelated")
    assert r.returncode == 0 and scanned(r) == 2, r.stderr
    sb.commit(repo, "c.md", FLAGGED)
    r = sb.push(repo, str(dest), "main:refs/heads/unrelated")
    assert blocked(r) and scanned(r) == 1, r.stderr


def test_commit_already_at_destination_needs_no_scan(sb: Sandbox):
    dest = sb.bare("dest.git")
    repo = sb.work("repo")
    sb.commit(repo, "a.md", CLEAN)
    assert sb.push(repo, str(dest), "main").returncode == 0
    r = sb.push(repo, str(dest), "main:refs/heads/copy")  # same commit under a new name
    assert r.returncode == 0 and scanned(r) == 0, r.stderr


def test_zero_scan_with_new_commit_is_refused(sb: Sandbox):
    """Safety net: if commit selection ever returns nothing for a commit the destination lacks, refuse."""
    dest = sb.bare("dest.git")
    repo = sb.work("repo")
    sha = sb.commit(repo, "a.md", CLEAN)
    original, cwd = scan.commits_in, os.getcwd()
    try:
        os.chdir(repo)
        scan.commits_in = lambda *a, **k: []  # simulate a selection bug
        report = scan.Report(redact=False)
        picked = scan.commits_for_push(f"refs/heads/main {sha} refs/heads/main {'0' * 40}\n", str(dest), report)
    finally:
        scan.commits_in = original
        os.chdir(cwd)
    assert picked == [] and any("[zero-scan]" in e for e in report.errors), report.errors


def test_unreadable_destination_scans_everything(sb: Sandbox):
    repo = sb.work("repo")
    sb.commit(repo, "a.md", CLEAN)
    sha = sb.commit(repo, "b.md", CLEAN)
    cwd = os.getcwd()
    try:
        os.chdir(repo)
        report = scan.Report(redact=False)
        picked = scan.commits_for_push(f"refs/heads/main {sha} refs/heads/main {'0' * 40}\n",
                                       str(sb.dir / "missing.git"), report)
    finally:
        os.chdir(cwd)
    assert len(picked) == 2 and any("couldn't list the destination" in w for w in report.warnings)


def test_branch_deletion_sends_nothing(sb: Sandbox):
    report = scan.Report(redact=False)
    picked = scan.commits_for_push(f"(delete) {'0' * 40} refs/heads/old {'1' * 40}\n", None, report)
    assert picked == [] and not report.errors


if __name__ == "__main__":
    failures = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            sb = Sandbox()
            try:
                fn(sb)
                print("ok", name)
            except AssertionError as e:
                failures += 1
                print("FAIL", name, "\n   ", str(e).strip()[:600])
            finally:
                sb.close()
    sys.exit(1 if failures else 0)
