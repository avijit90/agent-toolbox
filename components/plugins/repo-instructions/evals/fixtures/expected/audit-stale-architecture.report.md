# AGENTS.md Audit Report

## Grades

| Criterion | Grade |
|---|---|
| Commands & workflows | C |
| Architecture clarity | D |
| Purpose & Features clarity | B |
| Non-obvious patterns | C |
| Conciseness | B |
| Currency | D |
| Actionability | C |

**Summary:** 5 of 7 criteria below B.

## Not scored (with reason)

None.

## Findings

1. **Architecture**: The section names Flask, SQLite, and `app.py`, but the repository uses FastAPI, SQLAlchemy/Postgres, and `src/main.py`.
   *Reason:* Architecture clarity depends on the map matching the code a reader will open.
   *Evidence:* `AGENTS.md` line 9 says "Flask HTTP server" and "SQLite via raw SQL"; `src/main.py` imports `fastapi.FastAPI`; `pyproject.toml` lists `fastapi`, `sqlalchemy`, and `psycopg2-binary`.
2. **Currency**: Multiple claims are stale relative to the current repository.
   *Reason:* repo drift: Architecture stale makes the guidance actively misleading about the stack and entry point.
   *Evidence:* `AGENTS.md` line 9 ("entry point `app.py`") versus the actual `src/main.py`; `pyproject.toml` dependencies contradict "SQLite via raw SQL".
3. **Commands & workflows**: The documented install and run commands target files that no longer exist.
   *Reason:* Commands must be copy-pasteable from the repository as it exists today.
   *Evidence:* `AGENTS.md` lines 13-15 list `pip install -r requirements.txt` and `python app.py`; neither `requirements.txt` nor `app.py` is present.
4. **Non-obvious patterns**: The SQLite locking gotcha no longer applies to the Postgres-backed service.
   *Reason:* A stale gotcha sends readers to solve a problem the service does not have.
   *Evidence:* `AGENTS.md` line 19; `pyproject.toml` lists `psycopg2-binary`, so the datastore is Postgres, not SQLite.
5. **Actionability**: The architecture map does not lead to the real entry point.
   *Reason:* Readers cannot navigate from the documented path to the code.
   *Evidence:* `AGENTS.md` line 9 versus `src/main.py`, which defines the FastAPI application.

## Suggested replacements

### Architecture

```
## Architecture

FastAPI application, entry point `src/main.py`. SQLAlchemy models map to Postgres; migrations belong under Alembic. HTTP handlers are defined in `src/main.py`; no background worker is present yet.
```
