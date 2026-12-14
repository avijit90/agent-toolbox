# Dispatch API

`service.schedule` validates an ID and publishes a JSON event. `service.status` validates an ID and looks up its state in SQLite. SQLite is an observed datastore choice; no supplied record explains why it was chosen.

The published `job_id` is trimmed before dispatch.

Run `python3 -B -m unittest discover -s tests -v`. CI runs this command. Inputs must carry a non-blank string ID. Callers get `ValueError` for invalid input.

[Event boundary](docs/adr/0001-async-dispatch.md) records the decision to publish work asynchronously.
