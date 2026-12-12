# Dispatch system fixture

Treat `api/` and `worker/` as independent source repositories. No hosted history is supplied. A dashboard is mentioned in planning but its checkout is unavailable; do not invent its implementation.

The API publishes a `dispatch.requested` JSON event. The worker accepts that payload and records a delivery result. Use disposable output paths outside these source directories when exercising the flow.
