"""Publish only two synthetic calls, never real customer data."""
import json
import os
import time
from uuid import uuid4
from langsmith import Client, traceable, tracing_context
from langchain_core.tracers.langchain import wait_for_all_tracers
from demo import call, ROOT


@traceable(name="VisitDesk • confirm and reserve")
def reserve(outage: bool):
    row = call(1, "1", "Fridge not cooling, near Bank, 9 am")
    if row["action"] != "confirmed":
        raise ValueError("Expected confirmation before reservation")
    if outage:
        raise TimeoutError("Injected failure: mock booking API timed out before commit")
    return {"visit": row["visit"], "place": row["place"], "status": row["action"]}


if __name__ == "__main__":
    if not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_API_KEY first")
    client = Client()
    links = {}
    for fail in (False, True):
        uid = uuid4()
        with tracing_context(enabled=True, project_name="VisitDesk-Mock", client=client):
            try:
                reserve(fail, langsmith_extra={"run_id": uid})
            except TimeoutError:
                if not fail:
                    raise
        wait_for_all_tracers()
        client.flush()
        for attempt in range(12):
            try:
                run = client.read_run(uid)
                if run.end_time:
                    break
            except Exception:
                if attempt == 11:
                    raise
            time.sleep(2)
        assert run.end_time and bool(run.error) == fail
        links["failure" if fail else "success"] = client.share_run(uid)
        (ROOT / "trace-links.json").write_text(json.dumps(links, indent=2))
        print(run.status, list(links.values())[-1])
