from typing import TypedDict
from uuid import uuid4

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from backend.config import PG
from backend.extract import extract, temporary_request
from backend.storage import commit, database, logs, record

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
ASK = "What is the appliance problem, nearby landmark and preferred time slot?"
SAFETY = (
    "Stop using the appliance. Switch off and unplug only if safe. "
    "If there is smoke or fire, get out, stay out and call emergency services."
)


class State(TypedDict, total=False):
    thread: str
    visit: str
    key: str
    retry: str
    text: str
    transcript: list[str]
    attempt: int
    details: dict
    model: str
    action: str
    reason: str
    human: bool
    resolution: str
    offers: list
    replacement: str
    source: str
    place: str
    hold: bool
    faq: str


def calling(state):
    n = state.get("attempt", 0) + 1
    key = state["key"] if n == 1 else state["retry"]
    history = list(state.get("transcript", []))
    blocked = record(state, n, key)
    if blocked:
        return {"action": "blocked", "reason": blocked, "transcript": history, "attempt": n - 1}
    message = {
        "1": "Confirmed. " + ASK,
        "2": "Your visit is cancelled.",
        "3": "Let's reschedule. " + ASK,
        "": "No answer.",
    }.get(key, "Invalid key.")
    return {
        "attempt": n,
        "key": key,
        "transcript": history + [MENU, key or "[silence]", message],
    }


def route(state):
    if state.get("action") == "blocked" or state["key"] == "2":
        return "decision"
    if state["key"] in ("1", "3"):
        return "detail"
    return "calling" if state["attempt"] == 1 else "decision"


def detail(state):
    details, model = extract(state["text"])
    return {
        "details": details,
        "model": model,
        "hold": temporary_request(state["text"]),
        "transcript": state["transcript"] + [state["text"]],
    }


def policy(state):
    if state.get("action") == "blocked":
        return "blocked", state["reason"]
    if state["key"] == "2":
        return "cancelled", "Release reservation."
    if not state["key"]:
        return "pending", "No answer after retry. Hold slot for review."
    if state["key"] not in ("1", "3"):
        return "invalid", "Still invalid after one repeat. Hold slot for review."
    details = state["details"]
    if details["urgent"]:
        return "urgent", SAFETY
    if details["do_not_call"]:
        return "opt_out", "No more calls. Retain booking for human review."
    if state.get("hold"):
        return "review", "Pause calls until a person verifies the requested contact window."
    if details["intent"] == "away":
        return "away", "Availability retracted."
    if details["question"]:
        from backend.rag import answer

        outcome, fact = answer(details["question"])
        if outcome == "review" or details["intent"] == "question":
            return outcome, fact
        state["faq"] = fact
    if (
        details["intent"] != "visit"
        or details["certainty"] < 0.7
        or not all(details[k] for k in ["slot", "landmark", "problem"])
    ):
        return "review", "Details unclear. Keep the original reservation until clarified."
    return ("move" if state["key"] == "3" else "confirm"), "Check availability."


def decision(state):
    action, reason = policy(state)
    return commit(state, {"action": action, "reason": reason})


def handoff(state):
    resolution = interrupt(
        {"visit": state["visit"], "reason": state["reason"], "thread": state["thread"]}
    )
    if resolution not in ("Reviewed", "Assigned to specialist", "Follow-up arranged"):
        raise ValueError("Unknown resolution")
    with database() as db:
        if state.get("hold"):
            if resolution != "Follow-up arranged":
                raise ValueError(
                    "Verify the contact window and arrange follow-up before resuming calls."
                )
            db.execute(
                "UPDATE customers SET hold_thread=NULL WHERE hold_thread=%s", (state["thread"],)
            )
        db.execute(
            "UPDATE decisions SET resolution=%s WHERE thread=%s", (resolution, state["thread"])
        )
    logs.update_one({"_id": state["thread"]}, {"$set": {"resolution": resolution}})
    return {"resolution": resolution}


builder = StateGraph(State)
for node in (calling, detail, decision, handoff):
    builder.add_node(node.__name__, node)
builder.add_edge(START, "calling")
builder.add_conditional_edges("calling", route, ["calling", "detail", "decision"])
builder.add_edge("detail", "decision")
builder.add_conditional_edges(
    "decision", lambda state: "handoff" if state["human"] else END, ["handoff", END]
)
builder.add_edge("handoff", END)


def prepare():
    with PostgresSaver.from_conn_string(PG) as saver:
        saver.setup()


def run(data, thread):
    cfg = {"configurable": {"thread_id": thread}}
    with PostgresSaver.from_conn_string(PG) as saver:
        graph = builder.compile(checkpointer=saver)
        result = graph.invoke(data, cfg)
        wait = result.pop("__interrupt__", ())
        result["paused"] = bool(wait)
        return result


def call(visit, key, text="", retry=None):
    thread = str(uuid4())
    return run(
        {
            "thread": thread,
            "visit": visit,
            "key": key,
            "text": text,
            "retry": key if retry is None else retry,
        },
        thread,
    )


def resolve(thread, resolution):
    with database() as db:
        row = db.execute(
            """SELECT thread FROM decisions WHERE thread=%s AND human
                          AND resolution IS NULL""",
            (thread,),
        ).fetchone()
        if not row:
            raise ValueError("Review is closed or missing")
    return run(Command(resume=resolution), thread)
