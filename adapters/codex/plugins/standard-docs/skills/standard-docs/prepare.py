"""Verify bundled specialist materials and print their entry paths. Uses only local files."""

from pathlib import Path
from hashlib import sha256


def prepare(root):
    upstream = root / "upstream"
    expected = {}
    for line in (root / "upstream.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    found = {p.relative_to(upstream).as_posix(): p for p in upstream.rglob("*") if p.is_file()}
    if found.keys() != expected.keys():
        raise SystemExit(f"Bundled specialist inventory differs: {sorted(found.keys() ^ expected.keys())}")
    for name, path in found.items():
        if sha256(path.read_bytes()).hexdigest() != expected[name]:
            raise SystemExit(f"Bundled specialist checksum mismatch: {name}")

    entries = []
    for line in (root / "tools.lock").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            repo, revision, entry = line.split()
            name = f"{repo}/{entry}"
            if name not in found:
                raise SystemExit(f"Missing entry for {repo}@{revision}: {entry}")
            entries.append(found[name])
    return entries


if __name__ == "__main__":
    import tempfile
    from zipfile import ZipFile

    root = Path(__file__).resolve().parent
    expected = {}
    for line in (root / "upstream.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    with ZipFile(root / "upstream.zip") as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != set(expected):
            raise SystemExit("Bundled specialist inventory differs")
        contents = {name: archive.read(name) for name in names}
    for name, content in contents.items():
        if (Path(name).is_absolute() or ".." in Path(name).parts
                or sha256(content).hexdigest() != expected[name]):
            raise SystemExit(f"Bundled specialist checksum mismatch: {name}")
    extracted = Path(tempfile.mkdtemp(prefix="standard-docs-"))
    (extracted / "upstream.sha256").write_bytes((root / "upstream.sha256").read_bytes())
    (extracted / "tools.lock").write_bytes((root / "tools.lock").read_bytes())
    for name, content in contents.items():
        path = extracted / "upstream" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print(*prepare(extracted), sep="\n")
