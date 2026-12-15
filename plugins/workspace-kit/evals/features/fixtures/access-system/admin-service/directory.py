"""Persist administrator membership for the local evaluation fixture."""

import json
from pathlib import Path


class Directory:
    def __init__(self, path):
        self.path = Path(path)

    def initialize(self):
        if self.path.exists():
            raise ValueError("directory already exists")
        self._write(["outgoing@example.test"])
        return self.members()

    def members(self):
        if not self.path.exists():
            raise ValueError("initialize the directory first")
        return json.loads(self.path.read_text(encoding="utf-8"))

    def invite(self, email):
        members = self.members()
        if email in members:
            raise ValueError("administrator already exists")
        self._write(members + [email])
        return self.members()

    def remove(self, email):
        members = self.members()
        if email not in members:
            raise ValueError("administrator not found")
        if len(members) == 1:
            raise ValueError("cannot remove the last administrator")
        self._write([member for member in members if member != email])
        return self.members()

    def _write(self, members):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(sorted(members)) + "\n", encoding="utf-8")
