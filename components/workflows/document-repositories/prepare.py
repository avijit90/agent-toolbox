"""Make pinned upstream procedures available without installing anything in a target repo."""

import argparse
from pathlib import Path
import subprocess
import tempfile


def git(directory, *args):
    result = subprocess.run(
        ["git", "-C", str(directory), *args], check=True, text=True, stdout=subprocess.PIPE
    )
    return result.stdout.strip()


def prepare(cache, repo, revision, entries):
    base = cache / repo
    base.mkdir(parents=True, exist_ok=True)
    destination = base / revision
    if not destination.exists():
        with tempfile.TemporaryDirectory(dir=base) as scratch:
            staged = Path(scratch) / "checkout"
            staged.mkdir()
            git(staged, "init", "--quiet")
            git(staged, "remote", "add", "origin", f"https://github.com/{repo}.git")
            git(staged, "fetch", "--quiet", "--depth=1", "origin", revision)
            git(staged, "checkout", "--quiet", "--detach", revision)
            try:
                staged.rename(destination)
            except OSError:
                if not destination.is_dir():
                    raise
    if git(destination, "rev-parse", "HEAD") != revision or git(destination, "status", "--porcelain"):
        raise SystemExit(f"Unexpected or modified tool checkout at {destination}; use a clean cache.")
    for entry in entries:
        path = destination / entry
        if not path.is_file():
            raise SystemExit(f"Missing pinned procedure: {path}")
        print(path, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    cache = parser.parse_args().cache.resolve()
    packages = {}
    for line in Path(__file__).with_name("tools.lock").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            repo, revision, entry = line.split()
            packages.setdefault((repo, revision), []).append(entry)
    for (repo, revision), entries in packages.items():
        prepare(cache, repo, revision, entries)


if __name__ == "__main__":
    main()
