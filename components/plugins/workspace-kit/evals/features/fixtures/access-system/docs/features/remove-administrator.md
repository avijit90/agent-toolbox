# Remove administrator implementation

The CLI registers `remove` in `admin-cli/control.py:main`. It calls
`admin-service/directory.py:Directory.remove`, which checks membership and the
last-administrator invariant, then writes JSON. `Directory.members` reads it.

This is a code-navigation map. Consumer recipes belong in the functional map.
