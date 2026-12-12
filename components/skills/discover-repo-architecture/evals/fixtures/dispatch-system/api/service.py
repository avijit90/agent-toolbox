import json
import sqlite3


def require_id(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("id must be a non-blank string")
    return value


def schedule(job_id, publish):
    job_id = require_id(job_id)
    payload = {"type": "dispatch.requested", "job_id": job_id}
    publish(json.dumps(payload))
    return {"accepted": job_id}


def status(job_id, database):
    job_id = require_id(job_id)
    with sqlite3.connect(database) as connection:
        return connection.execute("select state from jobs where id = ?", (job_id,)).fetchone()
