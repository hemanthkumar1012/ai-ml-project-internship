"""Reset only the demo data, run the cases in order and write a reproducible report."""
import json
from agents import call,prepare
from config import ROOT
from storage import setup,snapshot,logs

cases = json.loads((ROOT/"frontend/cases.json").read_text(encoding="utf8"))
expected = ["invalid","pending","away","review","review","urgent","review","opt_out",
            "confirmed","cancelled"]


def simulate(c):
    return call(c["visit"],c["key"],c["text"])


def save(name,data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def run_cases():
    setup(True)
    prepare()
    save("extra.json",[simulate(c) for c in cases[10:]])
    setup(True)
    results = []
    for n,c in enumerate(cases[:10]):
        r = simulate(c)
        assert r["action"]==expected[n],r
        assert r["paused"]==(n<8),r
        results.append(r)
        print(c["visit"],r["action"],r["attempt"],r["reason"],flush=True)
    state = snapshot()
    bookings = {r["visit"]:r["slot"] for r in state["rows"]}
    assert len(state["rows"])==10 and len(state["attempts"])==12
    assert len(state["queue"])==8 and state["blocked"]==["V08"]
    assert state["waiting"]==["W3","W4"]
    assert results[0]["transcript"].count(results[0]["transcript"][0])==2
    assert [a["keypad"] for a in state["attempts"][:4]]==["7","7","",""]
    assert bookings["V02"]=="09:00" and bookings["W1"]=="09:00" and "V03" not in bookings
    assert bookings["V04"]==bookings["V05"]=="11:00"
    assert results[4]["offers"]==["16:00"]
    assert "unplug" in results[5]["reason"] and "₹" not in results[6]["reason"]
    assert bookings["V08"]=="14:00" and bookings["W2"]=="16:00"
    assert logs.count_documents({"mock":True,"human":True})==8
    doc = logs.find_one({"visit":"V06","mock":True})
    assert doc["details"]["urgent"] and doc["transcript"]
    save("mongo.json",doc)
    save("results.json",dict(state=state,results=results))
    report = ["# VisitDesk · integration run", "",
              f"Mock appointments for {state['day']} IST. Ten calls, twelve recorded attempts.",
              "", "| Visit | Scenario | Attempts | Action | Paused | Reason |",
              "|---|---|---:|---|---|---|"]
    for c,r in zip(cases,results):
        report.append(f"| {r['visit']} | {c['title']} | {r['attempt']} | {r['action']} | {r['paused']} | {r['reason']} |")
    report += ["","All eight required cases and both controls passed.",
               "W1 and W2 took the released slots. W3 and W4 remain eligible.",
               "The MongoDB handoff query returned eight documents. V08 is suppressed.",
               "See results.json for persisted rows, attempts and transcripts."]
    (ROOT/"results.md").write_text("\n".join(report)+"\n",encoding="utf8")
    return results


if __name__=="__main__":
    run_cases()
