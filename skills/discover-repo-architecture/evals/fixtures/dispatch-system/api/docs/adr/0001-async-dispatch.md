# 1. Publish dispatch work asynchronously

Status: accepted

Dispatch bursts exceed the delivery provider's request limit. Publish a `dispatch.requested` event with `job_id` so workers can drain bursts without holding the API request open. This adds an eventual-completion boundary; acceptance does not mean delivery has completed.
