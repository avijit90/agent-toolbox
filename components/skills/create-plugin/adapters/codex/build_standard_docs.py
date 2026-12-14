"""Build or verify the local Codex marketplace and its materialised standard-docs plugin."""

import argparse
import hashlib
import json
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from pathlib import Path
import sys

ADAPTERS = Path(__file__).resolve().parents[1]
ROOT = ADAPTERS.parents[3]
sys.path.insert(0, str(ADAPTERS / "claude"))
from build import plan_plugin

NAME = "standard-docs"
PLUGIN = ROOT / "adapters/codex/plugins" / NAME


# The archive is verified against the original lock before any member is written.
CODEx_PREPARE = r'''if __name__ == "__main__":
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
'''

def as_json(data):
    return (json.dumps(data, indent=2) + "\n").encode()


def output_files():
    plan = plan_plugin(ROOT, NAME, {})
    files = {PLUGIN / "LICENSE": (ROOT / "LICENSE").read_bytes()}
    for location, (kind, target) in plan.items.items():
        if kind == "link":
            for path in sorted(target.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    files[PLUGIN / location / path.relative_to(target)] = path.read_bytes()
        elif location != ".claude-plugin/plugin.json":
            raise ValueError(f"Unsupported component for Codex: {location}")
    # Codex recursively discovers SKILL.md files even outside the configured skills
    # directory. Keep upstream bytes in an opaque, deterministic archive.
    skill = PLUGIN / "skills" / NAME
    upstream = skill / "upstream"
    members = {p.relative_to(upstream).as_posix(): files.pop(p)
               for p in list(files) if upstream in p.parents}
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, content in sorted(members.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content, compress_type=ZIP_DEFLATED)
    files[skill / "upstream.zip"] = buffer.getvalue()
    prepare_path = skill / "prepare.py"
    prepare = files[prepare_path].decode()
    prepare = prepare[:prepare.index('if __name__ == "__main__":')]
    prepare += CODEx_PREPARE
    files[prepare_path] = prepare.encode()
    version = hashlib.sha256()
    for path, content in sorted(files.items()):
        version.update(path.relative_to(PLUGIN).as_posix().encode() + b"\0")
        version.update(hashlib.sha256(content).digest())
    files[PLUGIN / ".codex-plugin/plugin.json"] = as_json({
        "name": NAME, "version": "1.0.0+" + version.hexdigest()[:12],
        "description": plan.description, "skills": "./skills/",
    })
    files[ROOT / ".agents/plugins/marketplace.json"] = as_json({
        "name": "agent-toolbox", "interface": {"displayName": "Agent Toolbox"},
        "plugins": [{
            "name": NAME, "source": {"source": "local", "path": "./adapters/codex/plugins/standard-docs"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Developer Tools",
        }],
    })
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = output_files()
    links = [p for p in PLUGIN.rglob("*") if p.is_symlink()]
    if links:
        raise SystemExit("Codex installs require materialised files: " + ", ".join(map(str, links)))
    stale = [p for p in PLUGIN.rglob("*") if p.is_file() and p not in expected and "__pycache__" not in p.parts]
    if not args.check:  # a rebuild drops files an older source layout produced
        for path in stale:
            path.unlink()
        for directory in sorted((p for p in PLUGIN.rglob("*") if p.is_dir()), reverse=True):
            if not any(directory.iterdir()):
                directory.rmdir()
        stale = []
    for path, content in expected.items():
        if path.is_file() and path.read_bytes() == content:
            continue
        if args.check:
            stale.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
    if stale:
        raise SystemExit("Stale Codex distribution files:\n" + "\n".join(map(str, stale)))


if __name__ == "__main__":
    main()
