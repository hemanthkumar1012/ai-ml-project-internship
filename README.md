# VisitDesk • Voice AI Agent

**V. Hemanth Kumar** · Shramii AI/ML internship assignment

![Interactive district and safety handoff](overview.png)

**Try the [3D replay](https://github.com/hemanthkumar1012/ai-ml-project-internship/raw/refs/heads/main/VisitDesk.html)**. Download and open VisitDesk.html in a browser. It includes the dashboard, saved scenarios and evidence in one file. Drag to rotate the neighborhood, select V06 to inspect an urgent handoff, then replay V09 to see Hindi extraction. Use the live Python server below to edit replies.

The map is illustrative. Moving cars are decorative and unrelated to dispatch approval. Controls include zoom, pause and reset. Browsers without WebGL display a selectable visit list. Three.js is included under its [MIT license](THREE-LICENSE.txt).

A repair service has ten appointments tomorrow, three technicians and four waiting customers. VisitDesk simulates the phone menu in text, extracts bilingual details, and distinguishes a reserved slot from a visit that is safe to dispatch. All records are synthetic.

[Three-minute narrated demo](demo.mp4) · [Integration design, one page](integration.pdf) · [Database and call results](results.json) · [Ten JSONL examples](samples.jsonl)

### LangSmith runs

- [Success · confirmed reservation](https://aws.smith.langchain.com/public/bfa29fe0-4b65-4b3b-8365-18efc899d6e5/r)
- [Failure · injected booking timeout](https://aws.smith.langchain.com/public/5d4c8bc9-88a9-459b-a9a2-b90fef70e1f6/r)

The second run deliberately raises a timeout after the graph returns and before the simulated booking commit. A human handoff is a valid business outcome, so it would be misleading to label one as a failed trace.

## Run locally

Use Python 3.12. Create a virtual environment with `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in a POSIX shell.

```sh
python -m pip install -r requirements.txt
python demo.py --test
python -m unittest -v test_dispatch
python demo.py
python demo.py --call 1 3 "Fan broken, near Metro, 4 pm"
python server.py
```

Open [the console](http://127.0.0.1:8765/). The log, schedule and database views show the checked-in run from **28 December 2026** until a new database run replaces it. In Simulator, choose a scenario, edit the answer and press Run graph. Each experiment starts from the same ten visits and four eligible waiting customers. Experiments do not write to the database. Stop with Ctrl+C.

### Run both databases

Use dedicated demo databases. The writer replaces the mock queue and tomorrow's reservations in the visitdesk schema and appends response history. The Docker configuration binds only to loopback and uses development credentials.

```sh
docker compose up -d --wait
python demo.py --db
python server.py
```

Stop the console, then run `docker compose down`. Alternatively set DATABASE_URL and MONGO_URL to existing local PostgreSQL and MongoDB instances. Defaults are in [storage.py](storage.py). The console reads results.json on refresh. The database-free batch writes preview.json separately.

### Review workflow

Use **Call log → Human queue** to isolate the six escalations. Under **Evidence**, select PostgreSQL for the collision test, MongoDB for the urgent document, or Training data to inspect extraction pairs. The simulator includes two extra presets for a supported inspection price and a successful move. Run `python export_replay.py` after changing the interface or mock results to refresh the standalone file.

The regression suite also checks duplicate cancellation, an empty queue, cancelling all ten visits, Hindi safety and opt-out handling, stale text on silence, two proposed times, and a request for the original time.

## Agent flow

```mermaid
flowchart LR
 A[10 mock visits] --> B[Calling agent]
 B -->|1 or 3| C[Detail agent]
 B -->|2 or invalid or silence| D[Decision agent]
 C -->|Validated JSON| D
 D -->|Question| E[Retrieve FAQ and price policy]
 E -->|Grounded answer| F[Log response]
 E -->|Unknown| H[Human queue]
 D -->|Risk or uncertainty| H
 D -->|Reserve or release| G[Schedule and FIFO queue]
 D -->|Hold| F
 G --> F
 H --> F
 F --> I[(PostgreSQL)]
 F --> J[(MongoDB)]
```

LangGraph carries the call, transcript, schedule and waiting queue between nodes. The decision node owns the retrieval and scheduling branches. A human handoff writes a review record. There is no live call, SMS, or operator notification.

- **Language.** LangChain formats the prompt and validates output with Pydantic. The offline model uses a small character n-gram Naive Bayes classifier, priority rules and a field parser. Use “problem, landmark, time” in English or Hindi. Example: “फ्रिज खराब है, मंदिर के पास, दोपहर 2 बजे”. The offline parser is narrow and can misread unfamiliar phrasing. Times are 09:00, 11:00, 14:00 and 16:00 IST.
- **Optional hosted model.** Set VISIT_MODEL to a structured-output capable OpenAI model and OPENAI_API_KEY in the environment to enable ChatOpenAI calls for extraction and grounded answers. Use synthetic inputs only. This mode may incur charges. The recorded tests use the local model. Leave both variables unset for reproducible results.
- **Retrieval.** Character TF-IDF and cosine similarity rank the [FAQ and prices](faq.json). A topic check and minimum score of 0.34 reject weak matches. Offline answers use an extractive template. Hosted mode gives the model only the accepted policy. The inspection fee is ₹299. Total repair cost is unknown.
- **Scheduling.** All technicians are interchangeable. All waiting customers have opted into any opening. Keep uncertain slots blocked until reviewed. Only confirmed reservations are dispatchable. A cancellation or move fills the old slot FIFO. A replacement needs confirmation. The batch processes each customer once. The opt-out flag persists in SQL for future diallers.
- **Tracing.** Set LANGSMITH_API_KEY and the endpoint for your account, then run `python traces.py` to publish two new synthetic runs and save their URLs locally. The original runs used LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com. This command creates public links. Never use real data.

## Eight required cases

| Visit | Input | Observed decision |
|---|---|---|
| V01 | Press 7 | Invalid key, offer menu again and retain slot |
| V02 | Silence | Pending, hold for retry |
| V03 | Confirm then retract | Review changed availability |
| V04 | Maybe after lunch | Clarify before scheduling |
| V05 | Request 09:00 | All three occupied, keep existing slot for review |
| V06 | Burning smell | Urgent human handoff, suspend dispatch |
| V07 | Total repair cost | No supported price, escalate |
| V08 | Stop calling | Set suppression flag and queue booking review |

V09 confirms in Hindi. V10 cancels, giving W1 the 16:00 reservation with Anu. W2–W4 remain. Additional checks cover a successful move, English confirmation, supported and unsupported FAQs, and ten extraction examples. The JSONL is illustrative data for future fine-tuning. No foundation model was trained.

## Storage and evidence

PostgreSQL owns structured entities with relationships and integrity constraints. See [six tables](schema.sql) and [tomorrow's schedule query](schedule.sql). Use `SET search_path TO visitdesk` before running the SQL manually. A transaction locks the demo schedule during replacement. The primary key on (day, tech, slot) prevents double-booking. A second constraint prevents duplicate visits that day. A deliberate collision inside a savepoint verified rejection without losing the batch.

MongoDB stores variable-length transcripts, optional extraction fields and per-call reasons together. Each document ID corresponds to a SQL response UUID. The database section of results.json contains a saved document, the exact run filter and the SQL rows.

```js
use visitdesk
db.calls.find({human: true}, {visit: 1, action: 1, reason: 1})
```

Add the run field from results.json to isolate one batch. The two stores do not share an atomic transaction. The [integration design](integration.pdf) describes an outbox and retry strategy for a production deployment.

AI coding assistance was used for implementation, testing and documentation. The demo uses synthetic narration and captured console states.
