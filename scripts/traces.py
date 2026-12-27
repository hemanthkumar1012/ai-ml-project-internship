"""Share only synthetic traces. Uses the isolated demo schema."""

import os
import time
from uuid import uuid4

import psycopg
from langchain_core.tracers.langchain import wait_for_all_tracers
from langsmith import Client, traceable, tracing_context

from backend.agents import prepare
from backend.config import tomorrow
from backend.storage import database, setup
from scripts.demo import cases, save, simulate


@traceable(name="VisitDesk | Hindi confirmation")
def confirm():
    result = simulate(cases[8])
    assert result["action"] == "confirmed"
    return result


@traceable(name="VisitDesk | Competing reservation")
def conflict():
    # The database itself rejects this write and rolls back the transaction.
    with database() as db:
        db.execute("INSERT INTO schedule VALUES ('Raj',%s,'14:00','W4')", (tomorrow(),))


if __name__ == "__main__":
    if not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_API_KEY first")
    setup(True)
    prepare()
    client = Client()
    links = {}
    for fn in [confirm, conflict]:
        uid = uuid4()
        with tracing_context(enabled=True, project_name="VisitDesk-Mock", client=client):
            try:
                fn(langsmith_extra={"run_id": uid})
            except psycopg.errors.UniqueViolation as exc:
                assert fn == conflict and exc.diag.constraint_name == "schedule_pkey"
                print("Real SQLSTATE", exc.sqlstate, exc.diag.constraint_name)
        wait_for_all_tracers()
        client.flush()
        for i in range(15):
            try:
                run = client.read_run(uid)
                if run.end_time:
                    break
            except Exception:
                if i == 14:
                    raise
            time.sleep(1)
        assert run.end_time and bool(run.error) == (fn == conflict)
        label = "LangSmith success" if fn == confirm else "LangSmith database failure"
        links[label] = client.share_run(uid)
        print(run.status, links[label], flush=True)
    save("links.json", links)
