#!/usr/bin/env python3
"""Build a git repo for the drift eval from the before/ and after/ snapshots.

Usage:
    make_drift_repo.py <fixture-dir> <dest>

Creates <dest> with two commits on `main`: the before snapshot, then the after
snapshot ("Rework label worker"), which changes code but not docs. Git stores
directory snapshots poorly as fixtures (no nested .git in the repo), so the
history is rebuilt on demand.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ENV = {
    "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2026-12-01T10:00:00Z", "GIT_COMMITTER_DATE": "2026-12-01T10:00:00Z",
    "PATH": "/usr/bin:/bin:/usr/local/bin",
}


def run(dest: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(dest), *args], check=True, capture_output=True, env=ENV)


def build(fixture: Path, dest: Path) -> Path:
    if dest.exists():
        raise SystemExit(f"destination exists: {dest}")
    shutil.copytree(fixture / "before", dest)
    run(dest, "init", "-q", "-b", "main")
    run(dest, "add", "-A")
    run(dest, "commit", "-q", "-m", "Shipments service with docs")
    for item in dest.iterdir():
        if item.name != ".git":
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.copytree(fixture / "after", dest, dirs_exist_ok=True)
    run(dest, "add", "-A")
    run(dest, "commit", "-q", "-m", "Rework label worker: REDIS_URL, retries, 202, worker:labels")
    return dest


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
