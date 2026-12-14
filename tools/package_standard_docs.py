"""Build the three reproducible, standalone standard-docs ZIPs, or check for drift."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "standard-docs"
DIST = ROOT / "dist" / NAME
SKILL = ROOT / "components/skills" / NAME
CATALOG = "standard-docs-offline"


def source_files():
    files = {"LICENSE": (ROOT / "LICENSE").read_bytes()}
    for path in SKILL.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(ROOT / "components").as_posix()] = path.read_bytes()
    return files


def packaged_files(host, payload):
    prefix = f"standard-docs-{host}"
    if host == "portable":
        files = dict(payload)
    else:
        if host == "codex":
            source = ROOT / "adapters/codex/plugins" / NAME
            files = {f"plugins/{NAME}/{p.relative_to(source).as_posix()}": p.read_bytes()
                     for p in source.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        else:
            files = {f"plugins/{NAME}/{path}": content for path, content in payload.items()}
        config = ".codex-plugin" if host == "codex" else ".claude-plugin"
        manifest = f"{config}/plugin.json"
        source = ROOT / "adapters" / host / "plugins" / NAME
        files[f"plugins/{NAME}/{manifest}"] = (source / manifest).read_bytes()
        market_path = ".agents/plugins/marketplace.json" if host == "codex" else ".claude-plugin/marketplace.json"
        catalog = json.loads((ROOT / market_path).read_bytes())
        catalog["name"] = CATALOG
        item = next(item for item in catalog["plugins"] if item["name"] == NAME)
        local_path = f"./plugins/{NAME}"
        if host == "claude":
            item["source"] = local_path
            catalog["description"] = "Offline standard-docs distribution for Claude Code."
        else:
            item["source"]["path"] = local_path
            catalog["interface"]["displayName"] = "Standard docs (offline)"
        catalog["plugins"] = [item]
        files[market_path] = (json.dumps(catalog, indent=2) + "\n").encode()
    files["INSTALL.md"] = (ROOT / "docs/standard-docs.md").read_bytes()
    return {f"{prefix}/{name}": content for name, content in files.items()}


def archive(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as package:
        for name, content in sorted(files.items()):
            info = ZipInfo(name)  # Fixed timestamp and regular files on every platform.
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, content, compress_type=ZIP_DEFLATED)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-B", str(SKILL / "prepare.py")], check=True, stdout=subprocess.DEVNULL)
    for host in ("codex", "claude"):
        script = "build_standard_docs.py" if host == "codex" else "build.py"
        command = [sys.executable, "-B", str(ROOT / "components/skills/create-plugin/adapters" / host / script), "--check"]
        if host == "claude":
            command.extend(["--plugin", NAME])
        subprocess.run(command, check=True)
    payload = source_files()
    archives = {f"standard-docs-{host}.zip": archive(packaged_files(host, payload))
                for host in ("portable", "codex", "claude")}
    archives["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n"
                                     for name, data in sorted(archives.items())).encode()
    for name, data in archives.items():
        path = DIST / name
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"Rebuild {path} with {Path(__file__).name}")
        else:
            DIST.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
