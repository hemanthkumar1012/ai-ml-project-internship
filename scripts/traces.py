"""Share only synthetic traces. Uses the isolated demo schema."""

import os
import time
from uuid import uuid4

import psycopg
from langchain_core.tracers.langchain import wait_for_all_tracers
from langgraph.graph import END, START, StateGraph
from langsmith import Client, traceable, tracing_context

from backend.agents import State, calling, detail, prepare
from backend.config import tomorrow
from backend.storage import database, setup
from scripts.demo import cases, save, simulate


@traceable(name="VisitDesk | Hindi confirmation")
def confirm(scenario):
    result = simulate(scenario)
    assert result["action"] == "confirmed"
    return result


def careless_decision(state):
    """A faulty dispatcher that skips the availability check. PostgreSQL must stop it."""
    with database() as db:
        db.execute(
            "INSERT INTO schedule VALUES ('Raj',%s,%s,%s)",
            (tomorrow(), state["details"]["slot"], state["visit"]),
        )


@traceable(name="VisitDesk | Double booking rejected")
def conflict(scenario):
    # Real calling and detail agents, followed by the faulty dispatcher.
    graph = StateGraph(State)
    graph.add_node("calling", calling)
    graph.add_node("detail", detail)
    graph.add_node("decision", careless_decision)
    graph.add_edge(START, "calling")
    graph.add_edge("calling", "detail")
    graph.add_edge("detail", "decision")
    graph.add_edge("decision", END)
    graph.compile().invoke({**scenario, "thread": str(uuid4()), "retry": scenario["key"]})


# Raj already has a 14:00 visit, and W4 asks for the same time.
taken = {"visit": "W4", "key": "1", "text": "Fan not working, near Bank, 2 pm"}


if __name__ == "__main__":
    if not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_API_KEY first")
    setup(True)
    prepare()
    client = Client()
    links = {}
    for fn, scenario in [(confirm, cases[8]), (conflict, taken)]:
        uid = uuid4()
        with tracing_context(enabled=True, project_name="VisitDesk-Mock", client=client):
            try:
                fn(scenario, langsmith_extra={"run_id": uid})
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
