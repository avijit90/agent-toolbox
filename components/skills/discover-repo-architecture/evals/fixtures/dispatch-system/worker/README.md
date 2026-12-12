# Delivery worker

Read one `dispatch.requested` JSON event in `handler.handle` and write its result to the supplied output path. The event fields are documented by the API's ADR; there is no generated schema package.

Like the API, reject non-string or blank IDs. Unlike the API, malformed work returns a rejection record instead of raising an error, so a poison event does not stop the consumer loop. This exception is deliberate and documented here.

Run `python3 -B -m unittest discover -s tests -v`. No worker CI configuration is supplied; do not claim its tests are enforced in CI.
