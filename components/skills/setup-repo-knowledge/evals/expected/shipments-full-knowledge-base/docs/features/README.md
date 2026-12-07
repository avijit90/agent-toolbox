# Feature maps

How each feature is wired, from entry point to side effects. Read a feature's map before changing or debugging it.

- [Label printing](label-printing.md): `POST /shipments/:id/label` enqueues a `print` job on the `labels` queue; the worker process prints it.
