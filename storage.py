"""Read/write only synthetic repair_demo records."""
from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient
from config import PG, MONGO, TECHS, SLOTS, ROOT, tomorrow

client = MongoClient(MONGO, serverSelectionTimeoutMS=4000, connect=False)
logs = client.repair_demo.calls


@contextmanager
def database():
    with psycopg.connect(PG, row_factory=dict_row) as db:
        db.execute("SET search_path TO repair_demo")
        yield db


def setup(reset=False):
    with database() as db:
        db.execute((ROOT / "schema.sql").read_text())
        if reset:
            db.execute("TRUNCATE responses,decisions,schedule,waiting_list,visits,customers,technicians")
        if db.execute("SELECT 1 FROM visits").fetchone():
            return
        for tech in TECHS:
            db.execute("INSERT INTO technicians VALUES (%s)", (tech,))
        for i in range(14):
            v = f"V{i+1:02}" if i < 10 else f"W{i-9}"
            db.execute("INSERT INTO customers(id,name) VALUES (%s,%s)", (v, "Mock " + v))
            db.execute("INSERT INTO visits VALUES (%s,%s,%s)", (v,v,"booked" if i<10 else "waiting"))
            if i<10:
                db.execute("INSERT INTO schedule VALUES (%s,%s,%s,%s)",
                           (TECHS[i%3],tomorrow(),SLOTS[i//3],v))
            else:
                db.execute("INSERT INTO waiting_list VALUES (%s,%s)", (i-9,v))
    if reset:
        logs.delete_many({"mock": True})


def snapshot():
    with database() as db:
        rows = db.execute((ROOT / "schedule.sql").read_text()).fetchall()
        waiting = db.execute("SELECT visit FROM waiting_list ORDER BY position").fetchall()
        calls = db.execute("""SELECT DISTINCT ON (visit) thread,visit,action,reason,human,resolution
                            FROM decisions ORDER BY visit,created DESC""").fetchall()
        queue = db.execute("""SELECT thread,visit,action,reason FROM decisions WHERE human
                            AND resolution IS NULL ORDER BY (action='urgent') DESC,created""").fetchall()
        attempts = db.execute("SELECT visit,thread,attempt,keypad,reply FROM responses ORDER BY id").fetchall()
        blocked = db.execute("SELECT id FROM customers WHERE do_not_call").fetchall()
    return dict(day=str(tomorrow()), rows=rows, waiting=[w["visit"] for w in waiting],
                calls=calls, queue=queue, attempts=attempts, blocked=[b["id"] for b in blocked])


def record(s, number, key):
    with database() as db:
        customer = db.execute("""SELECT do_not_call FROM customers JOIN visits
            ON customers.id=visits.customer WHERE visits.id=%s FOR UPDATE""",(s["visit"],)).fetchone()
        if not customer or customer["do_not_call"]:
            return False
        db.execute("""INSERT INTO responses(thread,visit,attempt,keypad,reply)
                    VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                   (s["thread"],s["visit"],number,key,s["text"] if key in ("1","3") else ""))
        return True


def fill(db, old):
    row = db.execute("SELECT * FROM waiting_list ORDER BY position LIMIT 1 FOR UPDATE").fetchone()
    if row:
        v = row["visit"]
        db.execute("DELETE FROM waiting_list WHERE visit=%s",(v,))
        db.execute("INSERT INTO schedule VALUES (%s,%s,%s,%s)",
                   (old["technician"],old["day"],old["slot"],v))
        db.execute("UPDATE visits SET status='assigned' WHERE id=%s",(v,))
        return v


def reserve(db, visit, op, slot=None):
    # Serialize this small dispatch board. A DB constraint also guards other writers.
    db.execute("LOCK TABLE schedule IN SHARE ROW EXCLUSIVE MODE")
    old = db.execute("SELECT * FROM schedule WHERE visit=%s AND day=%s FOR UPDATE",
                     (visit,tomorrow())).fetchone()
    if not old:
        return {"action":"review","reason":"No active booking. Arrange a new visit manually."}
    if op in ("away","cancelled"):
        db.execute("DELETE FROM schedule WHERE visit=%s AND day=%s",(visit,tomorrow()))
        replacement = fill(db,old)
        reason = "Released the slot. " + (f"Assigned {replacement}." if replacement else "Queue empty.")
        if op=="away":
            reason += " Contact a person to reschedule."
        return dict(action=op,reason=reason,replacement=replacement)
    if old["slot"].strftime("%H:%M")==slot:
        if op=="move":
            return dict(action="review",reason="Same time requested. Clarify the new time.")
        return dict(action="confirmed",reason="The original time matches.",place=old["technician"]+" "+slot)
    taken = db.execute("SELECT technician,to_char(slot,'HH24:MI') AS slot FROM schedule WHERE day=%s",
                       (tomorrow(),)).fetchall()
    free = {h:[t for t in TECHS if dict(technician=t,slot=h) not in taken] for h in SLOTS}
    if not free.get(slot):
        offers = [h for h in free if free[h] and h!=old["slot"].strftime("%H:%M")]
        msg = "Available: "+", ".join(offers) if offers else "No other openings."
        return dict(action="review",reason="Slot full. Kept original booking. "+msg,offers=offers)
    tech = free[slot][0]
    db.execute("UPDATE schedule SET technician=%s,slot=%s WHERE day=%s AND visit=%s",
               (tech,slot,tomorrow(),visit))
    return dict(action="moved",reason=f"Moved to {tech} at {slot}.",place=tech+" "+slot,
                replacement=fill(db,old))


def commit(s, result):
    v = s["visit"]
    with database() as db:
        if result["action"] in ("confirm","move","away","cancelled"):
            result = reserve(db,v,result["action"],s.get("details",{}).get("slot"))
        if s.get("details",{}).get("do_not_call"):
            db.execute("UPDATE customers SET do_not_call=true WHERE id=(SELECT customer FROM visits WHERE id=%s)",(v,))
        human = result["action"] in ("urgent","review","opt_out","away","invalid","pending")
        if result["action"] not in ("blocked","answered"):
            db.execute("UPDATE visits SET status=%s WHERE id=%s",(result["action"],v))
        db.execute("INSERT INTO decisions(thread,visit,action,reason,human) VALUES (%s,%s,%s,%s,%s)",
                   (s["thread"],v,result["action"],result["reason"],human))
    doc = dict(s,**result,human=human,mock=True)
    doc["transcript"] = s["transcript"]+[result["reason"]]
    logs.replace_one({"_id":s["thread"]},doc,upsert=True)
    return doc
