"""Exercise extraction plus the actual decision policy without writing any bookings."""

import json
from pathlib import Path

from backend.agents import policy
from backend.extract import extract


def evaluate(case):
    text = case["text"]
    d, _ = extract(text)
    action, reason = policy({"details": d, "key": "1", "text": text})
    if action == "answered":
        outcome = reason.split("[")[-1].rstrip("]")
    elif action == "review":
        outcome = "review" if d["question"] else "unclear"
    else:
        outcome = {"confirm": "visit", "opt_out": "stop"}.get(action, action)
    for field in ("problem", "landmark", "slot"):
        if field in case and d[field] != case[field]:
            return f"{field}={d[field]}"
    return outcome


def check():
    cases = [
        json.loads(line)
        for line in Path(__file__)
        .with_name("conversation_cases.jsonl")
        .read_text(encoding="utf8")
        .splitlines()
    ]
    failures = []
    for case in cases:
        observed = evaluate(case)
        if observed != case["want"]:
            failures.append((case["text"], case["want"], observed))
    for mismatch in failures:
        print(mismatch)
    print(f"{len(cases) - len(failures)}/{len(cases)} conversation checks passed")
    return not failures


if __name__ == "__main__":
    raise SystemExit(0 if check() else 1)
