"""Use only against isolated demo databases. Replaces the synthetic fixtures."""

from fastapi.testclient import TestClient

from backend.server import app
from backend.storage import setup


def check_api():
    setup(True)
    with TestClient(app) as c:
        assert len(c.get("/api/state").json()["rows"]) == 10
        assert c.post("/api/calls", json={"visit": "+123", "key": "1"}).status_code == 422
        resp = c.post(
            "/api/calls",
            json={
                "visit": "V01",
                "key": "7",
                "retry": "1",
                "text": "Fridge not cooling near Bank 9 am",
            },
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["action"] == "confirmed", resp.text
        print("POST /api/calls", resp.status_code, "7 -> 1 confirmed")
        r = c.post("/api/calls", json={"visit": "V02", "key": ""}).json()
        assert r["paused"] and len(c.get("/api/state").json()["attempts"]) == 4
        path = "/api/reviews/" + r["thread"]
    with TestClient(app) as new:
        decision = {"resolution": "Reviewed"}
        assert new.post(path, json=decision).json()["resolution"] == "Reviewed"
        assert new.post(path, json=decision).status_code == 409
        assert not new.get("/api/state").json()["queue"]
        print("Review after restart: 200. Duplicate resolution: 409. Non-mock ID: 422.")


if __name__ == "__main__":
    check_api()
