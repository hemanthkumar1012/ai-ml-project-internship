from typing import TypedDict
from uuid import uuid4
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.postgres import PostgresSaver
from config import PG
from storage import database, record, commit, logs
from extract import extract

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
ASK = "What is the appliance problem, nearby landmark and preferred time slot?"
SAFETY = ("Stop using the appliance. Switch off and unplug only if safe. "
          "If there is smoke or fire, get out, stay out and call emergency services.")


class State(TypedDict,total=False):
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


def calling(s):
    n = s.get("attempt",0)+1
    key = s["key"] if n==1 else s["retry"]
    history = list(s.get("transcript",[]))
    if not record(s,n,key):
        return dict(action="blocked",transcript=history,attempt=n)
    message = {"1":"Confirmed. "+ASK,"2":"Your visit is cancelled.",
               "3":"Let's reschedule. "+ASK,"":"No answer."}.get(key,"Invalid key.")
    return dict(attempt=n,key=key,transcript=history+[MENU,key or "[silence]",message])


def route(s):
    if s.get("action")=="blocked" or s["key"]=="2":
        return "decision"
    if s["key"] in ("1","3"):
        return "detail"
    return "calling" if s["attempt"]==1 else "decision"


def detail(s):
    d,model = extract(s["text"])
    return dict(details=d,model=model,transcript=s["transcript"]+[s["text"]])


def policy(s):
    if s.get("action")=="blocked":
        return "blocked","Do-not-call active. No attempt made."
    if s["key"]=="2":
        return "cancelled","Release reservation."
    if not s["key"]:
        return "pending","No answer after retry. Hold slot for review."
    if s["key"] not in ("1","3"):
        return "invalid","Still invalid after one repeat. Hold slot for review."
    d = s["details"]
    if d["urgent"]:
        return "urgent",SAFETY
    if d["do_not_call"]:
        return "opt_out","No more calls. Retain booking for human review."
    if d["intent"]=="away":
        return "away","Availability retracted."
    if d["intent"]=="question":
        from rag import answer
        return answer(s["text"])
    if d["intent"]!="visit" or d["certainty"]<.7 or not all(d[k] for k in ["slot","landmark","problem"]):
        return "review","Details unclear. Keep the original reservation until clarified."
    return ("move" if s["key"]=="3" else "confirm"),"Check availability."


def decision(s):
    action,reason = policy(s)
    return commit(s,dict(action=action,reason=reason))


def handoff(s):
    resolution = interrupt(dict(visit=s["visit"],reason=s["reason"],thread=s["thread"]))
    if resolution not in ("Reviewed","Assigned to specialist","Follow-up arranged"):
        raise ValueError("Unknown resolution")
    with database() as db:
        db.execute("UPDATE decisions SET resolution=%s WHERE thread=%s",(resolution,s["thread"]))
    logs.update_one({"_id":s["thread"]},{"$set":{"resolution":resolution}})
    return {"resolution":resolution}


builder = StateGraph(State)
for node in (calling,detail,decision,handoff):
    builder.add_node(node.__name__,node)
builder.add_edge(START,"calling")
builder.add_conditional_edges("calling",route,["calling","detail","decision"])
builder.add_edge("detail","decision")
builder.add_conditional_edges("decision",lambda s:"handoff" if s["human"] else END,["handoff",END])
builder.add_edge("handoff",END)


def prepare():
    with PostgresSaver.from_conn_string(PG) as saver:
        saver.setup()


def run(data,thread):
    cfg = {"configurable":{"thread_id":thread}}
    with PostgresSaver.from_conn_string(PG) as saver:
        graph = builder.compile(checkpointer=saver)
        result = graph.invoke(data,cfg)
        wait = result.pop("__interrupt__",())
        result["paused"] = bool(wait)
        return result


def call(visit,key,text="",retry=None):
    thread = str(uuid4())
    return run(dict(thread=thread,visit=visit,key=key,text=text,
                    retry=key if retry is None else retry),thread)


def resolve(thread,resolution):
    with database() as db:
        row = db.execute("""SELECT thread FROM decisions WHERE thread=%s AND human
                          AND resolution IS NULL""",(thread,)).fetchone()
        if not row:
            raise ValueError("Review is closed or missing")
    return run(Command(resume=resolution),thread)
