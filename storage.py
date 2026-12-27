"""Persist a mock batch in a dedicated demo schema and document collection."""
import os
from uuid import uuid4
import psycopg
from pymongo import MongoClient
from agents import ROOT, TECHS

PG = os.getenv("DATABASE_URL", "postgresql://visit:demo@127.0.0.1:55432/postgres")
MONGO = os.getenv("MONGO_URL", "mongodb://127.0.0.1:57017")


def save(data):
    run = str(uuid4())
    docs = [dict(row, run=run, _id=str(uuid4())) for row in data["calls"]]
    with MongoClient(MONGO, serverSelectionTimeoutMS=4000) as client, psycopg.connect(PG) as db:
        logs = client.visitdesk.calls
        logs.database.command("ping")
        db.execute("CREATE SCHEMA IF NOT EXISTS visitdesk")
        db.execute("SET LOCAL search_path TO visitdesk")
        db.execute((ROOT / "schema.sql").read_text())
        db.execute("LOCK TABLE schedule IN EXCLUSIVE MODE")
        db.execute("DELETE FROM schedule WHERE day=%s", (data["day"],))
        db.execute("DELETE FROM waiting_list")
        for tech in TECHS:
            db.execute("INSERT INTO technicians VALUES (%s) ON CONFLICT DO NOTHING", (tech,))
        for row in docs + [dict(visit=f"W{i}", action="waiting" if f"W{i}" in data["waiting"]
                                else "assigned") for i in range(1, 5)]:
            v = row["visit"]
            db.execute("""INSERT INTO customers VALUES (%s,%s,%s)
                          ON CONFLICT (id) DO UPDATE SET do_not_call =
                          customers.do_not_call OR excluded.do_not_call""",
                       (v, "Mock " + v, row["action"] == "opt_out"))
            db.execute("""INSERT INTO visits VALUES (%s,%s,%s)
                          ON CONFLICT (id) DO UPDATE SET status=excluded.status""",
                       (v, v, row["action"]))
            if "key" in row:
                db.execute("INSERT INTO responses(id,visit,keypad,decision,reason) VALUES (%s,%s,%s,%s,%s)",
                           (row["_id"], v, row["key"], row["action"], row["reason"]))
        for pos, v in enumerate(data["waiting"], 1):
            db.execute("INSERT INTO waiting_list VALUES (%s,%s)", (pos, v))
        for place, v in data["schedule"].items():
            tech, slot = place.split("/")
            db.execute("INSERT INTO schedule VALUES (%s,%s,%s,%s)", (data["day"], tech, slot, v))
        try:
            with db.transaction():
                db.execute("INSERT INTO schedule VALUES (%s,'Anu','09:00','W4')", (data["day"],))
        except psycopg.errors.UniqueViolation as ex:
            assert ex.diag.constraint_name == "schedule_pkey"
        else:
            raise AssertionError("Duplicate slot accepted")
        rows = db.execute((ROOT / "schedule.sql").read_text()).fetchall()
        assert len(rows) == 10
        logs.insert_many(docs)
        query = {"run": run, "human": True}
        queue = sorted(d["visit"] for d in logs.find(query))
        assert queue == ["V03", "V04", "V05", "V06", "V07", "V08"]
        return {"rows": rows, "duplicate": "Rejected by schedule_pkey",
                "query": query, "queue": queue, "document": logs.find_one({"run": run, "visit": "V06"})}
