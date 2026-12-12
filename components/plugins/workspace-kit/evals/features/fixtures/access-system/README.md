# Access system evaluation fixture

This is a disposable local example, not Foundation product code. Treat `admin-cli/` and `admin-service/` as two participating source repositories. The supported consumer interface is the CLI; importing store methods is not consumer-path verification.

Run from this directory with Python 3 only:

```bash
python3 admin-cli/control.py --db /tmp/access-example/accounts.json init
python3 admin-cli/control.py --db /tmp/access-example/accounts.json invite replacement@example.test
python3 admin-cli/control.py --db /tmp/access-example/accounts.json list
python3 admin-cli/control.py --db /tmp/access-example/accounts.json remove outgoing@example.test
```

Choose a new disposable database path for each scenario. `init` seeds the outgoing administrator and refuses an existing database. `list` reads persisted state. Removal of the last administrator must fail without changing stored membership. The mock test is run with `python3 -m unittest discover -s tests -v`; it replaces the directory at the CLI boundary.

## Documentation conventions

Functional Feature maps belong in `knowledge/capabilities/` and Journey maps in `knowledge/paths/`; each directory has an `index.md`. Follow these names rather than introducing another docs hierarchy. IDs remain stable through a command rename. `docs/features/remove-administrator.md` is an existing implementation map.

## Operational context

The documented current transfer-of-administration procedure is: an operator adds the replacement administrator, confirms that person is listed as active, then removes the outgoing administrator. The resulting membership must contain the replacement and omit the outgoing person. There is no approval or notification system specified here. Future process ideas should be distinguished from current behavior.
