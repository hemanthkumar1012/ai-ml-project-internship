# Running and testing VisitDesk

[Back to the README](../README.md)

## Local configuration

The [Compose file](../compose.yaml) binds PostgreSQL to 127.0.0.1:55432 and MongoDB to 127.0.0.1:57017. Keep this unauthenticated demonstration on a local machine. To override defaults, copy [.env.example](../.env.example) to `.env` in the repository root and restart FastAPI.

| Setting | Purpose |
|---|---|
| VISIT_MODEL | Use `local` for the recorded demo and test suite. A model identifier enables the optional ChatOpenAI path. |
| OPENAI_API_KEY, OPENAI_BASE_URL | Credentials and optional compatible endpoint for hosted inference. Calls may incur charges. |
| DATABASE_URL, MONGO_URL | Dedicated mock stores only. |
| LANGSMITH_API_KEY, LANGSMITH_ENDPOINT | Required to create and share new traces. Keep keys out of Git. |

For frontend development, start FastAPI as described in the README. Run `npm --prefix frontend run dev` in another terminal. Vite proxies API calls to port 8765.

## Reset and verify

Run one command at a time with the server stopped. The database tests, demo and trace scripts replace the PostgreSQL records in the repair_demo schema and the mock documents in MongoDB repair_demo.calls. Each call gets a new thread ID. LangGraph keeps checkpoints separately in PostgreSQL.

| Command | Effect |
|---|---|
| `python -m tests.check_language` | Check the 53 written inputs without changing reservations. |
| `python -m unittest -v tests.test_fresh` | Reset mock data per scenario and test the review findings and contact preferences. |
| `python -m unittest -v tests.test_combinations` | Run 72 time and landmark combinations without touching the databases. |
| `python -m unittest -v` | Exercise the graph, HTTP routes, checkpoint resume, database constraints and concurrent claims. |
| `python -m scripts.demo` | Rebuild tomorrow’s schedule, write the report and refresh the saved examples. |
| `python -m scripts.export_replay` | Bundle the current frontend build and evidence into VisitDesk.html. |
| `python -m scripts.traces` | Publish two synthetic LangSmith runs using your configured account. |

Run the demo again after the date changes in India. To start with untouched appointments, use `python -c "from backend.storage import setup; setup(reset=True)"` instead of the demo.

## Follow a call

The [calling agent](../backend/agents.py) checks the do-not-call flag before each attempt. Invalid keys and silence get one retry. A review pauses the graph. An operator’s selection records a resolution on that thread. It cannot authorize a dangerous dispatch or automatically pick a new time.

The [local extractor](../backend/extract.py) uses character n-grams, Naive Bayes and explicit rules. LangChain validates eight fields with Pydantic. The certainty values are routing heuristics. The ten [training pairs](../samples.jsonl) are examples for future training. The [53 conversation cases](../tests/conversation_cases.jsonl) are regression tests used while improving the parser, so they cannot establish accuracy on new customers.

The optional chat model must return the same schema. The local path handles malformed responses. During testing, a small Qwen2.5 0.5B model incorrectly escalated a routine fault. Evaluate any replacement with synthetic inputs before use.

[FAQ retrieval](../backend/rag.py) ranks entries in the [bilingual price list](../backend/faq.json) by TF-IDF cosine similarity. A weak score, mismatched topic or unfamiliar qualifier triggers review. The agent can quote the inspection fee. It cannot infer a repair price or promise weekend availability.

## Inspect the databases

Run `SET search_path TO repair_demo` before the [SQL query](../backend/sql/schedule.sql). PostgreSQL serializes writes to this small schedule. One unique constraint protects technician, day and slot. Another prevents a visit from occupying two places that day. A production service could lock individual slots to allow more simultaneous updates.

In mongosh, find calls that reached a person.

```js
use repair_demo
db.calls.find({human: true}, {visit: 1, action: 1, reason: 1, resolution: 1})
```

A SQL commit and MongoDB write can fail independently. The [integration design](../integration.pdf) describes an outbox and reconciliation for production. The current mock app does not implement distributed transactions.

## Capture traces and rebuild the replay

The trace script publishes a Hindi confirmation followed by a competing reservation for Raj at 14:00. PostgreSQL rejects the second insert with SQLSTATE 23505. The script checks the failure and writes the public URLs to [links.json](../evidence/links.json). Review those links before sharing. Run the demo and replay exporter again after tracing.

The replay reads the Vite build in `dist/`. Rebuild it after changing React files. The neighborhood is illustrative. Moving vehicles do not signal dispatch approval. The [Three.js license](../frontend/THREE-LICENSE.txt) is bundled with the replay.

## Voice and safety

Use synthetic replies only. Browser speech recognition may send audio to the browser provider. Chrome tests verified typed calls, review actions and both language settings with simulated callbacks. Headless Chrome produced no transcript with a synthetic audio input and reported no installed speech voices.

The safety prompt follows [Fire Kills guidance](https://firekills.campaign.gov.uk/prevention/) and [Cambridgeshire Fire and Rescue Service](https://www.cambsfire.gov.uk/home-safety/specific-safety-advice/electrical-safety/).
