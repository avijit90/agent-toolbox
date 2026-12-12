import json
from pathlib import Path


def handle(payload, output):
    event = json.loads(payload)
    job_id = event.get("job_id")
    if event.get("type") != "dispatch.requested" or not isinstance(job_id, str) or not job_id.strip():
        return {"rejected": True}
    result = {"job_id": job_id, "state": "delivered"}
    Path(output).write_text(json.dumps(result), encoding="utf-8")
    return result
