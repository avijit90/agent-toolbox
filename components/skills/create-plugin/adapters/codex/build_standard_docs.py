"""Build or verify the local Codex marketplace and its materialised standard-docs plugin."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ADAPTERS = Path(__file__).resolve().parents[1]
ROOT = ADAPTERS.parents[3]
sys.path.insert(0, str(ADAPTERS / "claude"))
from build import plan_plugin

NAME = "standard-docs"
PLUGIN = ROOT / "adapters/codex/plugins" / NAME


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
