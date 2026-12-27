# Conversation test results

All inputs use synthetic appliance visits and the local model. The tests measure specific expected outcomes. They cannot predict customer accuracy or an interview score.

| Check | Passed | Scope |
|---|---:|---|
| [Assignment run](../results.md) | 8/8 plus 2 controls | Calls, retries, schedule, waiting list and human handoffs |
| [Original cases](../tests/conversation_cases.jsonl) | 53/53 | Extraction, policy and FAQ retrieval |
| [Additional conversations](../tests/fresh_conversations.jsonl) | 24/24 | First run with LangGraph, PostgreSQL and MongoDB |
| [Review examples](../tests/test_fresh.py) | 6/6 | Five reported failures and a combined visit and fee question |
| [Model path](../tests/test_model.py) | 9/9 | Scripted model replies, invented fields, provider failure, changed prices and the new price list |
| [Combinations](../tests/test_combinations.py) | 72/72 | Three problems × three landmarks × eight time expressions |

The 24 replies and their expected outcomes were written before the fixes. The developer could see the examples while coding. The 72 combinations were constructed afterward. Both sets are reproducible regression tests. Neither is an independent customer evaluation.

## Decisions worth checking

- A request to avoid calls before 11 am keeps the booking and pauses automated attempts. The reviewer must verify the contact window and choose **Follow-up arranged**. The simulator has no timed callback scheduler. A permanent opt-out stays active even after review.
- A request for 9 at night cannot take a morning slot. Conflicting times go to review.
- A denied burning smell alone leads to clarification. A separate report of sparks still triggers urgent handling.
- An explicit withdrawal releases the visit to the first waiting customer. A conditional statement or conflicting correction keeps the reservation for review.
- A time proposal can move a booking. A supported inspection question can accompany the move and the answer includes the FAQ reference. A missing answer goes to a person and preserves the old booking.

## Reproduce

Follow the [development guide](development.md) with dedicated mock databases. Stop the API before running the suite because the tests replace mock rows and documents.

```sh
python -m unittest -v
python -m scripts.demo
```

The tests count individual inputs inside unittest methods. The saved dashboard represents the assignment run. The extra test calls run separately to keep the original ten visits easy to inspect.

## Browser and database checks

Chrome loaded all six offline views and ten map markers. Against the live local API, a temporary restriction disabled the simulator. Arranging follow-up restored it. A subsequent move displayed the sourced inspection price. The browser checks used typed replies. Microphone accuracy and Hindi audio remain unverified.

The [concurrent claim test](../tests/test_claim.py) used two synchronized PostgreSQL clients. One moved to 16:00 and the other retained 09:00. The API checks also resumed a review after restart and rejected a second resolution.
