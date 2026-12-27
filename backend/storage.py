"""Read/write only synthetic repair_demo records."""

from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient

from backend.config import MONGO, PG, SLOTS, SQL, TECHS, tomorrow

client = MongoClient(MONGO, serverSelectionTimeoutMS=4000, connect=False)
logs = client.repair_demo.calls


@contextmanager
def database():
    with psycopg.connect(PG, row_factory=dict_row) as db:
        db.execute("SET search_path TO repair_demo")
        yield db


def setup(reset=False):
    with database() as db:
        db.execute((SQL / "schema.sql").read_text())
        if reset:
            db.execute(
                "TRUNCATE responses,decisions,schedule,waiting_list,visits,customers,technicians"
            )
        if db.execute("SELECT 1 FROM visits").fetchone():
            return
        for tech in TECHS:
            db.execute("INSERT INTO technicians VALUES (%s)", (tech,))
        day = tomorrow()
        for index in range(10):
            visit = f"V{index + 1:02}"
            add_visit(db, visit, "booked")
            slot, technician = divmod(index, len(TECHS))
            db.execute(
                "INSERT INTO schedule VALUES (%s,%s,%s,%s)",
                (TECHS[technician], day, SLOTS[slot], visit),
            )
        for position in range(1, 5):
            visit = f"W{position}"
            add_visit(db, visit, "waiting")
            db.execute("INSERT INTO waiting_list VALUES (%s,%s)", (position, visit))
    if reset:
        logs.delete_many({"mock": True})


def add_visit(db, visit, status):
    db.execute("INSERT INTO customers(id,name) VALUES (%s,%s)", (visit, "Mock " + visit))
    db.execute("INSERT INTO visits VALUES (%s,%s,%s)", (visit, visit, status))


def snapshot():
    with database() as db:
        rows = db.execute((SQL / "schedule.sql").read_text()).fetchall()
        waiting = db.execute("SELECT visit FROM waiting_list ORDER BY position").fetchall()
        calls = db.execute("""SELECT DISTINCT ON (visit) thread,visit,action,reason,human,resolution
                            FROM decisions ORDER BY visit,created DESC""").fetchall()
        queue = db.execute("""SELECT thread,d.visit,action,reason,(c.hold_thread=d.thread) AS hold
                            FROM decisions d JOIN visits v ON v.id=d.visit JOIN customers c ON c.id=v.customer WHERE human
                            AND resolution IS NULL ORDER BY (action='urgent') DESC,created""").fetchall()
        attempts = db.execute(
            "SELECT visit,thread,attempt,keypad,reply FROM responses ORDER BY id"
        ).fetchall()
        held = db.execute("SELECT id FROM customers WHERE hold_thread IS NOT NULL").fetchall()
        blocked = db.execute("SELECT id FROM customers WHERE do_not_call").fetchall()
    return {
        "day": str(tomorrow()),
        "rows": rows,
        "waiting": [w["visit"] for w in waiting],
        "calls": calls,
        "queue": queue,
        "attempts": attempts,
        "held": [h["id"] for h in held],
        "blocked": [b["id"] for b in blocked],
    }


def record(state, number, key):
    with database() as db:
        customer = db.execute(
            """SELECT do_not_call,hold_thread FROM customers JOIN visits
            ON customers.id=visits.customer WHERE visits.id=%s FOR UPDATE""",
            (state["visit"],),
        ).fetchone()
        if not customer or customer["do_not_call"]:
            return "Do-not-call active. No attempt made."
        if customer["hold_thread"]:
            return "Contact window awaiting review. No attempt made."
        db.execute(
            """INSERT INTO responses(thread,visit,attempt,keypad,reply)
                    VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (
                state["thread"],
                state["visit"],
                number,
                key,
                state["text"] if key in ("1", "3") else "",
            ),
        )
        return None


def fill(db, old):
    row = db.execute(
        "SELECT * FROM waiting_list ORDER BY position LIMIT 1 FOR UPDATE"
    ).fetchone()
    if row:
        visit = row["visit"]
        db.execute("DELETE FROM waiting_list WHERE visit=%s", (visit,))
        db.execute(
            "INSERT INTO schedule VALUES (%s,%s,%s,%s)",
            (old["technician"], old["day"], old["slot"], visit),
        )
        db.execute("UPDATE visits SET status='assigned' WHERE id=%s", (visit,))
        return visit


def reserve(db, visit, op, slot=None):
    # Serialize this small dispatch board. A DB constraint also guards other writers.
    db.execute("LOCK TABLE schedule IN SHARE ROW EXCLUSIVE MODE")
    old = db.execute(
        "SELECT * FROM schedule WHERE visit=%s AND day=%s FOR UPDATE", (visit, tomorrow())
    ).fetchone()
    if not old:
        return {
            "action": "review",
            "reason": "No active booking. Arrange a new visit manually.",
        }
    if op in ("away", "cancelled"):
        db.execute("DELETE FROM schedule WHERE visit=%s AND day=%s", (visit, tomorrow()))
        replacement = fill(db, old)
        reason = "Released the slot. " + (
            f"Assigned {replacement}." if replacement else "Queue empty."
        )
        if op == "away":
            reason += " Contact a person to reschedule."
        return {"action": op, "reason": reason, "replacement": replacement}
    if old["slot"].strftime("%H:%M") == slot:
        if op == "move":
            return {"action": "review", "reason": "Same time requested. Clarify the new time."}
        return {
            "action": "confirmed",
            "reason": "The original time matches.",
            "place": old["technician"] + " " + slot,
        }
    taken = db.execute(
        "SELECT technician,to_char(slot,'HH24:MI') AS slot FROM schedule WHERE day=%s",
        (tomorrow(),),
    ).fetchall()
    occupied = {(row["technician"], row["slot"]) for row in taken}
    free = {time: [tech for tech in TECHS if (tech, time) not in occupied] for time in SLOTS}
    if not free.get(slot):
        offers = [h for h in free if free[h] and h != old["slot"].strftime("%H:%M")]
        msg = "Available: " + ", ".join(offers) if offers else "No other openings."
        return {
            "action": "review",
            "reason": "Slot full. Kept original booking. " + msg,
            "offers": offers,
        }
    tech = free[slot][0]
    db.execute(
        "UPDATE schedule SET technician=%s,slot=%s WHERE day=%s AND visit=%s",
        (tech, slot, tomorrow(), visit),
    )
    return {
        "action": "moved",
        "reason": f"Moved to {tech} at {slot}.",
        "place": tech + " " + slot,
        "replacement": fill(db, old),
    }


def commit(state, result):
    visit = state["visit"]
    with database() as db:
        if result["action"] in ("confirm", "move", "away", "cancelled"):
            result = reserve(db, visit, result["action"], state.get("details", {}).get("slot"))
        if state.get("faq"):
            result["reason"] += " " + state["faq"]
        if state.get("hold"):
            db.execute(
                "UPDATE customers SET hold_thread=%s WHERE id=(SELECT customer FROM visits WHERE id=%s)",
                (state["thread"], visit),
            )
            result["reason"] += " Request: " + state["text"]
        if state.get("details", {}).get("do_not_call"):
            db.execute(
                "UPDATE customers SET do_not_call=true WHERE id=(SELECT customer FROM visits WHERE id=%s)",
                (visit,),
            )
        human = result["action"] in (
            "urgent",
            "review",
            "opt_out",
            "away",
            "invalid",
            "pending",
        )
        if result["action"] not in ("blocked", "answered"):
            db.execute("UPDATE visits SET status=%s WHERE id=%s", (result["action"], visit))
        db.execute(
            "INSERT INTO decisions(thread,visit,action,reason,human) VALUES (%s,%s,%s,%s,%s)",
            (state["thread"], visit, result["action"], result["reason"], human),
        )
    doc = dict(state, **result, human=human, mock=True)
    doc["transcript"] = state["transcript"] + [result["reason"]]
    logs.replace_one({"_id": state["thread"]}, doc, upsert=True)
    return doc
