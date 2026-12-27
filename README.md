# VisitDesk · Voice AI for appliance repair

**V. Hemanth Kumar | Shramii AI/ML internship**

[Download standalone 3D replay](https://github.com/hemanthkumar1012/ai-ml-project-internship/raw/refs/heads/main/VisitDesk.html) · [Three-minute demo](demo.mp4) · [Integration design](integration.pdf) · [Test results](results.md) · [Interview guide](EXPLAIN.md)

![VisitDesk service district](overview.png)

The service confirms ten mock visits for tomorrow in India. Three technicians cover four time windows. Four waiting customers are assumed to accept any opening in queue order. Every call is simulated. No phone numbers or telephony accounts are used.

Download VisitDesk.html and open it in a browser to explore the saved calls. For editable calls, speech and working review controls, start the application below.

## Start locally

Use Python 3.12, Node 22.12 or later, npm and Docker Compose v2. From a clean checkout create a virtual environment with `python -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in a POSIX shell. Copy .env.example to .env. The default model runs without credentials.

```sh
python -m pip install -r requirements.txt
docker compose -p visitdeskcheck up -d --wait
npm --prefix frontend ci
npm --prefix frontend run build
python demo.py
python -m uvicorn server:app --host 127.0.0.1 --port 8765
```

Open [the dashboard](http://127.0.0.1:8765) or [FastAPI documentation](http://127.0.0.1:8765/docs). Stop the application with Ctrl+C and the databases with `docker compose -p visitdeskcheck down`. Use a dedicated development PostgreSQL database and MongoDB instance. The credentials and loopback ports in compose.yaml are for local mock data only. Never expose this unauthenticated demo to the internet.

**Reset policy.** demo.py, traces.py and the database tests replace the fixtures in PostgreSQL schema repair_demo and the mock documents in MongoDB repair_demo.calls. LangGraph stores its own checkpoints in PostgreSQL. Each call uses a new UUID. Run reset tools one at a time with the server stopped. To begin with ten untouched appointments, run `python -c "from storage import setup; setup(True)"` instead of demo.py. Rerun the simulation after the calendar date changes.

## Try it

1. Drag the neighborhood, select V06 and inspect the urgent transcript. Decorative vehicles do not indicate dispatch authorization. If WebGL is unavailable, use the visit list.
2. In Call simulator, pick a visit and press 1, 2 or 3. An invalid key or silence exposes a retry selector. The default repeats the first response. One HTTP request simulates up to two attempts.
3. Choose Hindi or English, turn on spoken prompts and select Speak reply. Check the transcription before submitting. Use synthetic phrases only. Browser recognition can use an external service. Microphone permission, installed voices and browser support vary. Typed input always works. Try “फ्रिज खराब है, मंदिर के पास, दोपहर 2 बजे” or “AC noisy, near Metro, 4 pm”.
4. A call writes to both stores. Reviews shows active LangGraph interrupts. Choose a resolution to resume that exact thread. This records the operator's disposition. It does not authorize unsafe dispatch or choose a new appointment. An opt-out stays active.
5. Evidence contains the SQL, MongoDB example, policies, [ten JSONL pairs](samples.jsonl) and report. [Saved results](results.json) represent a reset run. Further live calls change only the local database views.

## Graph

```mermaid
flowchart TD
  A[Mock visit] --> B[Calling agent checks suppression]
  B -->|blocked| D[Decision agent]
  B -->|invalid or silence, retry once| B
  B -->|cancel or retries exhausted| D
  B -->|confirm or change| C[Detail agent]
  C -->|eight validated fields| D
  D -->|question| R[Retrieve FAQ and price policy]
  R -->|approved answer or unknown| P[Persist decision]
  D -->|reserve, hold or release| P
  P --> SQL[(PostgreSQL)]
  P --> M[(MongoDB)]
  P -->|needs review| H[Checkpoint and interrupt]
  H -->|operator resumes| U[Save resolution]
  P -->|complete| E[End]
  U --> E
```

## Models and retrieval

LangChain builds the prompt and parses the output into the strict Details schema. VISIT_MODEL=local runs a small character n-gram Naive Bayes intent model with rules for fields, ambiguity, retractions, safety and consent. The certainty values are heuristic, not calibrated probabilities. Use comma-separated fields for the most reliable extraction. The ten JSONL records illustrate future fine-tuning. They do not represent a held-out accuracy study.

For optional chat inference set VISIT_MODEL to a model identifier, OPENAI_API_KEY and optionally OPENAI_BASE_URL in .env. Restart the process. A LangChain ChatOpenAI call then returns JSON through the same parser. Invalid responses fall back locally. A hosted endpoint may charge for calls. The test suite uses local mode. An optional local Qwen2.5 0.5B trial extracted fields but incorrectly flagged a routine fault as urgent. Evaluate a hosted model independently before relying on it.

The [FAQ](faq.json) is a small bilingual retrieval corpus. TF-IDF and cosine similarity rank individual question variants. The top match must pass a minimum score, topic check and vocabulary check. For example, “weekend” asks for more than the hours policy covers. The graph sends that question to a person. This conservative rule can also escalate a valid question with unfamiliar wording. LangChain formats an extractive reply with a policy ID. No total repair price is inferred from the inspection fee.

Try “My fridge is not cooling. I live by City Mall. Please come at 11 am.” or “फ्रिज खराब है मंदिर के पास कल सुबह 9 बजे आना”. The local parser recognizes common landmark markers, spoken hours and Hindi numerals written as words. An ambiguous time or missing landmark leaves the reservation in place.

## Storage and concurrency

PostgreSQL owns customer suppression flags, visit status, technicians, queue positions, individual responses, decisions and the final schedule. Foreign keys link these records. Structured columns and transactions protect the reservation rules. A primary key on technician, day and slot and a second unique constraint on day and visit prevent collisions. The writer serializes schedule changes with a table lock, checks capacity and moves the old row only when a target exists. Filling a vacancy happens in the same transaction. This conservative lock suits the small scenario. At larger scale use a slot inventory with row locks.

Use `SET search_path TO repair_demo` before the [schedule query](schedule.sql). See the [schema](schema.sql). The two-connection test races for one remaining place. A separate test deliberately violates the primary key.

MongoDB stores each variable-length transcript, optional extracted fields, decision, reason and resolution as one document. Its ID matches the PostgreSQL decision thread. See the [saved document](mongo.json).

```js
use repair_demo
db.calls.find({human:true},{visit:1,reason:1,action:1,resolution:1})
```

PostgreSQL and MongoDB do not share a transaction. The [one-page integration plan](integration.pdf) proposes an outbox and reconciliation for partial failures. A real deployment also needs authentication, consent records, retention controls and live operator staffing.

## Verification and tracing

```sh
python check_language.py
python test_dispatch.py -v
python demo.py
python export_replay.py
```

Run the suite with VISIT_MODEL=local. The first command runs [53 conversation checks](conversation_cases.jsonl) through extraction and policy routing without writing bookings. These are developer-written regression examples used during the fixes, not a measure of real-world accuracy. The database suite resets both mock stores. demo.py restores the ten-call example and writes results.md, results.json, extra.json and mongo.json. The exporter bundles the current Vite build and saved results. Browser testing verified the typed flow and review controls. Headless Chrome denied actual microphone access. Browser speech depends on the user's device.

- [Success · Hindi confirmation](https://aws.smith.langchain.com/public/1376f7a7-63a6-4b6a-83b1-deb3156a70ce/r)
- [Failure · PostgreSQL duplicate booking](https://aws.smith.langchain.com/public/774c45c4-d438-4340-94d3-7ba852660cfd/r)

The latest local verification passed **13 tests**, including the 53 conversational regression cases. In Chrome, a free-form landmark response confirmed the correct time, a refund question paused for review, and “Please never ring me again” disabled the next call. A synthetic audio test in headless Chrome produced no transcript during the observation window and reported no installed speech voices. Voice playback and recognition still require a compatible browser and device.

To reproduce, set LANGSMITH_API_KEY and the appropriate LANGSMITH_ENDPOINT in .env, then run `python traces.py`. This explicitly publishes two synthetic traces. A second transaction tries to take Raj's occupied 14:00 slot. PostgreSQL raises SQLSTATE 23505 and rolls back. The script checks the error before sharing the trace. It writes links.json. Run demo.py and the exporter again afterward. Keep credentials out of Git.

[Demo narration](demo-script.md) · [Implementation and 20 review questions](EXPLAIN.md) · [Three.js license](THREE-LICENSE.txt)

AI coding assistance was used for development, testing and documentation. The demo uses synthetic narration, recorded console states and a live review action. Safety wording follows [Fire Kills electrical safety guidance](https://firekills.campaign.gov.uk/prevention/) and [Cambridgeshire Fire and Rescue Service](https://www.cambsfire.gov.uk/home-safety/specific-safety-advice/electrical-safety/).
