# VisitDesk | 20-minute review

## Walkthrough

**0–3 minutes.** Open the map. Each pin represents a synthetic visit. The cars are decorative. Show the call log. Ten customers generated twelve attempts because one call got a wrong key and another got silence.

**3–7 minutes.** Replay V09 and V05. Explain why a slot is held when the requested time is full. Only the server version writes new responses. Use the standalone file for repeatable demonstrations.

**7–11 minutes.** Open agents.py. The graph checks suppression, logs an attempt, optionally collects details, then makes one decision. The review node pauses with a thread ID. In the live app, assign the urgent review to a specialist. Show the queue shrinking and the call count staying fixed.

**11–15 minutes.** Open schedule.sql and the MongoDB example. Point to W1 and W2 on the board. Show the second LangSmith trace. The database issued the error. No application exception was substituted.

**15–20 minutes.** Explain the eight cases, limitations, how to reproduce the tests and which design changes would be required before live calling.

## File guide

| File | Purpose and design choice |
|---|---|
| README.md | Start here for installation, evidence and limitations. |
| .env.example, config.py | Separate model, secrets and database locations from behavior. Tomorrow is calculated in India time. |
| requirements.txt, compose.yaml | Python dependencies and two local database services on loopback. |
| agents.py | LangGraph state, retry edge, detail node, policy decisions, PostgreSQL checkpoint and interrupt/resume. |
| extract.py | Pydantic schema, classifier, bilingual field parser and optional chat model. Explicit safety and suppression rules take priority. |
| rag.py, faq.json | Search approved bilingual examples and build a source-labelled reply. Missing information goes to a person. |
| storage.py | Database connections, seed, attempt checks, slot transactions, log writes and read models. |
| schema.sql, schedule.sql | Relational constraints and the query for tomorrow's board. |
| server.py | FastAPI validates mock identifiers and requests, serves the dashboard and exposes review actions. |
| demo.py | Resets the mock data and checks the required sequence. Extra examples run before a second reset to isolate their effects. |
| test_claim.py | Two independent database connections cross a barrier and compete for one opening. |
| test_api.py | HTTP validation, successful retry, checkpoint resume after restart and duplicate-resolution rejection. |
| test_dispatch.py | Runs the full database, policy, suppression and extraction checks. |
| check_language.py, conversation_cases.jsonl | Run 53 written examples against the actual extraction and decision functions. Compare each action or FAQ source and any expected fields to the labels. |
| traces.py, links.json | Generate and locate one success and one actual SQL exception trace. |
| results.md, results.json, extra.json | Human-readable outcomes, complete saved run and independent extra replays. |
| samples.jsonl, mongo.json | Ten labelled training pairs and an actual saved urgent-case document. |
| frontend/main.jsx | React navigation, state refresh, schedule, log, operator queue and evidence. |
| frontend/Map.jsx, frontend/district.js | React owns the scene lifetime. Three.js batches geometry and projects visit markers onto the screen. |
| frontend/Simulator.jsx | Keypad, automatic retry selection, browser recognition, speech synthesis and structured outcome. |
| frontend/cases.json | Shared scenario definitions for the UI and tests. |
| frontend/icons.js, frontend/style.css, frontend/extra.css | Vector icons, responsive dashboard, keypad and review layout. |
| frontend/public/three.min.js, THREE-LICENSE.txt | Vendored 3D library and its license. |
| frontend/index.html, frontend/vite.config.js | Browser entry point, local development proxy and production output directory. |
| frontend/package.json, frontend/package-lock.json | Node commands and locked frontend packages. |
| export_replay.py, VisitDesk.html | Build and open a standalone snapshot. It cannot change database state. |
| integration.pdf | One-page design for a future booking platform. Proposed endpoints differ from the local simulator. |
| overview.png, demo.mp4, demo-script.md | Screenshot, narrated walkthrough and script. |
| .gitignore, .gitattributes | Exclude credentials, runtime caches and build output. Preserve binary files. |
| EXPLAIN.md | This file is a rehearsal guide. |

## Twenty likely questions

1. **Why use a graph?** A wrong key loops once, a cancellation skips extraction, and a review can pause for hours. Explicit edges make those paths visible.
2. **What does the state contain?** The mock visit ID, thread ID, key, attempt count, reply, transcript, validated details and decision.
3. **What prevents infinite retries?** The calling node increments the count. Only attempt one can route back to calling.
4. **What happens after silence?** Both attempts are stored. The booking stays reserved and an operator receives the case.
5. **Why release V03 but keep V04?** V03 explicitly withdraws availability. V04 gives an uncertain preference without cancelling the original time.
6. **How does a review resume?** PostgreSQL stores the checkpoint. The same thread ID and a resume command return an operator decision from the interrupt.
7. **Could a resumed node dial again?** No. The interrupt lives in its own node, separate from the database writes that record attempts.
8. **Why use a model and rules?** The model handles varied wording. Rules protect high-priority cases such as danger and opt-outs. Neither guarantees perfect interpretation.
9. **What does certainty mean?** It is a routing heuristic. It has not been calibrated against real customer calls.
10. **How does retrieval work?** Character n-grams represent each FAQ wording. Cosine similarity finds the closest entry. A threshold, topic check and vocabulary check restrict the answer. A refund question can mention the inspection fee without being answered by the price list.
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

## Honest review notes

The demonstration uses mock data, a local intent model, controlled replay and a live review action. AI tools helped produce the code and supporting material. The recorded test run used Docker PostgreSQL and MongoDB. Synthetic speech callback tests cover the UI wiring only. They cannot establish microphone transcription accuracy or verify the sound of a Hindi voice.
