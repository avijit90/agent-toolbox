"""The supported public control surface for the local access fixture."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "admin-service"))
from directory import Directory  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description="Manage administrator membership")
    parser.add_argument("--db", required=True, help="Disposable membership JSON file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Seed the outgoing administrator")
    commands.add_parser("list", help="Read persisted membership")
    add = commands.add_parser("invite", help="Add an active administrator immediately")
    add.add_argument("email")
    remove = commands.add_parser("remove", help="Remove an administrator, preserving at least one")
    remove.add_argument("email")
    args = parser.parse_args(argv)
    directory = Directory(args.db)
    try:
        if args.command == "init":
            members = directory.initialize()
        elif args.command == "list":
            members = directory.members()
        elif args.command == "invite":
            members = directory.invite(args.email)
        else:
            members = directory.remove(args.email)
    except ValueError as error:
        print(json.dumps({"error": str(error)}))
        return 2
    print(json.dumps({"administrators": members}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
