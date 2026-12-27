# VisitDesk

A bilingual voice agent for scheduling appliance repairs. Built by V. Hemanth Kumar for the Shramii AI/ML internship.

[Watch the 3-minute demo](demo.mp4) · [Download the interactive replay](https://github.com/hemanthkumar1012/ai-ml-project-internship/raw/refs/heads/main/VisitDesk.html) · [Read the test results](results.md)

VisitDesk calls ten mock customers to confirm tomorrow’s visits. Three technicians share the schedule, and four customers are waiting for an opening. If someone cancels, the first customer in line gets the slot. If the answer is unclear, the agent keeps the reservation and asks a person to review it.

![VisitDesk dispatch dashboard with ten homes and a selected repair request](docs/overview.png)

## Try it in a minute

Download `VisitDesk.html` and open it in your browser. The replay contains saved calls and needs no installation.

- **V03** changes their mind after confirming. See who gets the released slot.
- **V05** requests a full time slot. The agent offers an alternative and keeps the original booking.
- **V09** confirms in Hindi. Inspect the extracted problem, landmark and visit time.

For editable calls, browser speech and review actions, run the app locally. All data is synthetic. The app never dials a real phone number.

## Run locally

Use Python 3.12, Node.js 22.12 or later, npm and Docker Compose v2. Run these commands from the repository root.

**1. Create and activate a virtual environment.**

```sh
python -m venv .venv
```

| Shell | Activation command |
|---|---|
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| macOS or Linux | `source .venv/bin/activate` |

**2. Install dependencies and start the databases.** The default model works without API keys.

```sh
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
docker compose -p visitdeskcheck up -d --wait
```

**3. Load the demo and start FastAPI.** The demo resets the mock records in both databases. Use the supplied local services or dedicated test databases.

```sh
python -m scripts.demo
python -m uvicorn backend.server:app --host 127.0.0.1 --port 8765
```

Open [VisitDesk](http://127.0.0.1:8765) or the [API explorer](http://127.0.0.1:8765/docs). Stop the server with Ctrl+C. Run `docker compose -p visitdeskcheck down` to stop the databases.

## How a call works

```mermaid
flowchart TD
  A[Calling agent] -->|Wrong key or silence, retry once| A
  A -->|Confirm or reschedule| B[Detail agent]
  A -->|Cancel, blocked or retries exhausted| C[Decision agent]
  B -->|Validated fields| C
  C -->|Question| D[Search FAQ and prices]
  D --> E[Record outcome]
  C -->|Book, release or hold| E
  E --> F[(PostgreSQL)]
  E --> G[(MongoDB)]
  E -->|Needs a person| H[Pause for review]
  H -->|Resume the same thread| I[Record resolution]
```

**PostgreSQL** stores customers, technicians, visits, the waiting list, attempts, decisions and reservations. A transaction moves a booking and fills its old slot together. A unique key prevents two visits from taking the same technician and time. [Schema](backend/sql/schema.sql) · [Schedule query](backend/sql/schedule.sql)

**MongoDB** keeps the transcript, extracted fields, decision and resolution in one document. The document ID matches the graph thread ID, so a reviewer can follow the entire call. [Example document](evidence/mongo.json)

## Verify the submission

| Material | Link |
|---|---|
| All eight required scenarios and two controls | [Results](results.md) · [Saved run](evidence/results.json) |
| Additional conversation tests | [Results and limitations](docs/validation.md) · [24 inputs](tests/fresh_conversations.jsonl) |
| LangSmith traces | [Hindi confirmation](https://aws.smith.langchain.com/public/1376f7a7-63a6-4b6a-83b1-deb3156a70ce/r) · [Rejected double booking](https://aws.smith.langchain.com/public/774c45c4-d438-4340-94d3-7ba852660cfd/r) |
| Platform integration | [One-page design](integration.pdf) |
| Training data | [Ten bilingual JSONL examples](samples.jsonl) |
| Walkthrough | [Demo script](docs/demo-script.md) · [Code guide and 20 review questions](docs/EXPLAIN.md) |

With the local databases running and the API stopped, run `python -m unittest -v`. The suite resets the mock records. Run `python -m scripts.demo` afterward to restore the example schedule.

The suite includes 53 original replies, 24 additional conversations and 72 combinations of problems, landmarks and times. Browser speech depends on microphone access and installed voices. Testing verified typed input and simulated speech events. Real microphone accuracy and Hindi playback remain unverified.

## Project layout

| Folder | Contents |
|---|---|
| [backend](backend/) | FastAPI, LangGraph, language extraction, FAQ retrieval and storage |
| [frontend](frontend/) | React dashboard, phone simulator and 3D map |
| [scripts](scripts/) | Demo data, offline replay and trace capture |
| [tests](tests/) | Conversation, API and scheduling tests |
| [evidence](evidence/) | Saved calls, database examples and trace links |
| [docs](docs/) | Walkthrough, implementation notes and setup options |

See the [developer guide](docs/development.md) for configuration, model limits, database queries and reproduction steps. AI tools assisted with coding and documentation. The video uses synthetic narration.
