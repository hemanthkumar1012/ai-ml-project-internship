from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from backend.config import tomorrow
from backend.storage import database, reserve, setup, snapshot


def race():
    setup(True)
    with database() as db:
        db.execute("INSERT INTO schedule VALUES ('Dev',%s,'16:00','W1')", (tomorrow(),))
        db.execute("DELETE FROM waiting_list WHERE visit='W1'")
    gate = Barrier(2)

    def claim(v):
        with database() as db:
            gate.wait(timeout=10)
            return v, reserve(db, v, "move", "16:00")["action"]

    with ThreadPoolExecutor(2) as pool:
        outcomes = dict(pool.map(claim, ["V01", "V02"]))
    assert sorted(outcomes.values()) == ["moved", "review"]
    rows = snapshot()["rows"]
    for v, outcome in outcomes.items():
        row = next(r for r in rows if r["visit"] == v)
        assert row["slot"] == ("16:00" if outcome == "moved" else "09:00")
    assert len({(r["technician"], r["slot"]) for r in rows}) == len(rows)
    print("Two synchronized database clients:", outcomes, "loser kept 09:00")
    return outcomes


if __name__ == "__main__":
    race()
    setup(True)
    print("Seed:", len(snapshot()["rows"]), snapshot()["waiting"])
