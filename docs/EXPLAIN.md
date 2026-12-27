# VisitDesk in 20 minutes

[Project overview](../README.md) · [Developer guide](development.md) · [Demo script](demo-script.md)

## Walkthrough

**0–3 minutes.** Open the map. Each pin represents a synthetic visit. The cars are decorative. Show the call log. Ten customers generated twelve attempts because one call got a wrong key and another got silence.

**3–7 minutes.** Replay V09 and V05. Explain why a slot is held when the requested time is full. Only the server version writes new responses. Use the standalone file for repeatable demonstrations.

**7–11 minutes.** Open [the graph](../backend/agents.py). The graph checks suppression, logs an attempt, optionally collects details, then makes one decision. The review node pauses with a thread ID. In the live app, assign the urgent review to a specialist. Show the queue shrinking and the call count staying fixed.

**11–15 minutes.** Open [the schedule query](../backend/sql/schedule.sql) and [a saved document](../evidence/mongo.json). Point to W1 and W2 on the board. Show the second LangSmith trace. The database issued the error. No application exception was substituted.

**15–20 minutes.** Explain the eight cases, limitations, how to reproduce the tests and which design changes would be required before live calling.

## Where to find the code

Start with [the API](../backend/server.py). Follow a request from `POST /api/calls` into `call()` in [agents.py](../backend/agents.py). The graph collects details, chooses an action and passes it to `commit()` in [storage.py](../backend/storage.py).

| Area | Files | Responsibility |
|---|---|---|
| [Backend](../backend/) | server.py, config.py | HTTP routes, configuration, India time and paths shared with the replay |
| | agents.py, extract.py | Call routing, retry, field extraction and review checkpoints |
| | rag.py, faq.json | Retrieve an approved policy or ask for help |
| | storage.py, sql/schema.sql, sql/schedule.sql | Reservations, transaction boundaries, transcripts and daily schedule |
| [Dashboard](../frontend/src/) | main.jsx, Overview.jsx, Evidence.jsx, ui.jsx | Navigation, visit details, evidence and shared table components |
| | Simulator.jsx, Map.jsx, district.js | Phone controls, speech, interactive markers and the 3D scene |
| | style.css, icons.js | Layout, responsive styles and controls |
| [Frontend setup](../frontend/) | cases.json, index.html, vite.config.js | Shared scenarios, browser entry point and development proxy |
| | package.json, package-lock.json, public/three.min.js, THREE-LICENSE.txt | Dependencies, build commands and licensed 3D library |
| [Scripts](../scripts/) | demo.py, export_replay.py, traces.py | Run the examples, bundle the offline page and publish synthetic traces |
| [Tests](../tests/) | test_dispatch.py, test_claim.py, test_api.py | Workflow, concurrent reservations and restart checks |
| | check_language.py, conversation_cases.jsonl | Check 53 written replies against expected decisions and fields |
| | test_fresh.py, fresh_conversations.jsonl | Run new replies, review examples and conflicting signals through the graph and both stores |
| | test_combinations.py | Vary problems, landmarks and time phrases across 72 parser checks |
| [Evidence](../evidence/) | results.json, extra.json, mongo.json, links.json | Saved run, extra replays, urgent case and shared traces |

The setup files stay at the repository root alongside the five items linked in the submission email. The [README](../README.md) links to each item.

## Twenty likely questions

1. **Why use a graph?** A wrong key loops once, a cancellation skips extraction, and a review can pause for hours. Explicit edges make those paths visible.
2. **What does the state contain?** The mock visit ID, thread ID, key, attempt count, reply, transcript, validated details and decision.
3. **What prevents infinite retries?** The calling node increments the count. Only attempt one can route back to calling.
4. **What happens after silence?** Both attempts are stored. The booking stays reserved and an operator receives the case.
5. **Why release V03 but keep V04?** V03 explicitly withdraws availability. V04 gives an uncertain preference without cancelling the original time.
6. **How does a review resume?** PostgreSQL stores the checkpoint. The same thread ID and a resume command return an operator decision from the interrupt.
7. **Could a resumed node dial again?** No. The interrupt lives in its own node, separate from the database writes that record attempts.
8. **Why use a model and rules?** Gemini handles varied wording when a key is set. A small local classifier does this job without a key. Rules protect danger, opt-outs and exact times in both modes. Neither guarantees perfect interpretation.
9. **What does certainty mean?** It is a routing heuristic. It has not been calibrated against real customer calls.
10. **How does retrieval work?** Character n-grams represent each FAQ wording. Cosine similarity finds the closest entry. A threshold, topic check and vocabulary check restrict the answer. With Gemini on, the model only words the approved entry, and a changed number is rejected. A refund question can mention the inspection fee without being answered by the price list.
11. **Why avoid quoting ₹299 for a repair?** It covers inspection only. The FAQ does not specify total repair cost.
12. **How is double booking prevented?** The primary key identifies a technician, day and slot. An additional constraint permits one visit reservation per day.
13. **How did you test concurrency?** Two independent transactions competed for one slot. One won and the other retained its original time.
14. **Why lock the schedule table?** Ten bookings make serialization affordable. A larger service should lock only relevant slot rows and retry conflicts.
15. **What if the waiting list is empty?** The released slot stays open. A cancellation does not require a replacement.
16. **Why two databases?** PostgreSQL enforces shared booking rules. MongoDB stores different transcript shapes and optional fields together for review.
17. **What if MongoDB fails after SQL commits?** The booking may exist without the corresponding document. A transactional outbox and idempotent worker would repair that gap. The integration page describes this proposed change.
18. **What does the failed trace demonstrate?** A competing insert triggered PostgreSQL unique violation 23505. The transaction rolled back and the original reservation survived.
19. **How does voice work?** Browser speech APIs request hi-IN or en-IN. Users can correct recognized text before sending. Permission denial or missing voices leave typed input available. No real phone line is connected.
20. **What would you improve next?** Test bilingual conversations with consent, calibrate uncertainty, add an operator identity system, and monitor failed writes. The small optional Qwen trial over-escalated a routine fault, so it is not the default.

## What the demo covers

The demonstration uses mock data, a local intent model, controlled replay and a live review action. AI tools helped produce the code and supporting material. The recorded test run used Docker PostgreSQL and MongoDB. Synthetic speech callback tests cover the UI wiring only. They cannot establish microphone transcription accuracy or verify the sound of a Hindi voice.
