"""Run the assignment fixtures or a custom call. All records are synthetic."""
import argparse
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from agents import graph, ROOT, TECHS, SLOTS, extract

CASES = [
    ("7", "", "invalid"),
    ("", "", "pending"),
    ("1", "Actually, I will not be home", "review"),
    ("1", "Come sometime after lunch, maybe", "review"),
    ("3", "AC noisy, near Central Park, 9 am", "review"),
    ("1", "There is a burning smell from the appliance", "urgent"),
    ("1", "How much will the repair cost?", "review"),
    ("1", "Do not call me again", "opt_out"),
    ("1", "फ्रिज खराब है, मंदिर के पास, दोपहर 2 बजे", "confirmed"),
    ("2", "", "cancelled")]


def seed():
    places = [f"{t}/{h}" for h in SLOTS for t in TECHS]
    return {p: f"V{i:02}" for i, p in enumerate(places[:10], 1)}, [f"W{i}" for i in range(1, 5)]


def call(i, key, text, state=None, config=None):
    schedule, waiting = seed() if state is None else state
    return graph.invoke(dict(visit=f"V{i:02}", key=key, text=text, schedule=schedule,
                             waiting=waiting, human=False), config=config)


def batch():
    state = seed()
    rows = []
    for i, (key, text, expected) in enumerate(CASES, 1):
        output = call(i, key, text, state)
        assert output["action"] == expected, output
        assert len(set(output["schedule"].values())) == len(output["schedule"]) == 10
        state = output["schedule"], output["waiting"]
        rows.append({k: v for k, v in output.items() if k not in ("schedule", "waiting")})
    assert state[0]["Anu/16:00"] == "W1"
    return dict(day=str(datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)),
                calls=rows, schedule=state[0], waiting=state[1])


def verify():
    r = batch()
    assert all(r["calls"][i]["human"] for i in range(2, 8))
    assert "full" in r["calls"][4]["reason"]
    assert r["calls"][8]["details"]["landmark"] == "मंदिर"
    assert call(1, "1", "What is the visit fee?")["source"] == "P1"
    assert call(1, "1", "Who owns the company?")["action"] == "review"
    moved = call(1, "3", "Fan broken, near Metro, 4 pm")
    assert moved["action"] == "moved" and moved["replacement"] == "W1"
    assert call(4, "1", "Washer leaks, near Park, 11 am")["action"] == "confirmed"
    for line in (ROOT / "samples.jsonl").read_text(encoding="utf8").splitlines():
        ex = json.loads(line)
        assert extract.invoke({"reply": ex["input"]}).model_dump() == ex["output"], ex
    print("PASS: eight edge cases, two controls, four additional calls and ten extraction samples")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--test", action="store_true")
    cli.add_argument("--db", action="store_true")
    cli.add_argument("--call", nargs=3, metavar=("VISIT_NUMBER", "KEY", "REPLY"))
    args = cli.parse_args()
    if args.test:
        verify()
    elif args.call:
        i, key, reply = args.call
        print(json.dumps(call(int(i), key, reply), ensure_ascii=False, indent=2))
    else:
        data = batch()
        if args.db:
            from storage import save
            data["database"] = save(data)
        path = ROOT / ("results.json" if args.db else "preview.json")
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")
        print(path)
        for row in data["calls"]:
            print(row["visit"], row["action"], row["reason"])
