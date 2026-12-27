import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { MapView, Icon } from "./Map";
import { Simulator } from "./Simulator";
import cases from "./cases.json";
import "./style.css";
import "./extra.css";

const offline = window.saved;
const names = [
  "Overview",
  "Call simulator",
  "Schedule",
  "Call log",
  "Reviews",
  "Evidence",
];
const repo = "https://github.com/hemanthkumar1012/ai-ml-project-internship";
async function api(path, data) {
  const res = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!res.ok)
    throw Error(
      "Request failed (" + res.status + "). Check the server or refresh.",
    );
  return res.json();
}
function Table({ heads, rows }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {heads.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((cells, i) => (
            <tr key={i}>
              {cells.map((x, j) => (
                <td key={j}>{x}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Badge({ a }) {
  return <b className={a}>{a.replaceAll("_", " ")}</b>;
}

function Overview({ d, choose, idx, go, visits }) {
  const r = visits[idx],
    slot = d.rows.find((x) => x.visit === r.visit);
  const stats = [
    [
      "phone",
      "Customers called",
      new Set(d.attempts.map((a) => a.visit)).size,
      "#eee9ff",
      "#6744d6",
      3,
    ],
    ["users", "Technicians", 3, "#dff6ef", "#00816c", 2],
    ["alert", "Open reviews", d.queue.length, "#ffe8eb", "#d2415e", 4],
    ["clock", "Still waiting", d.waiting.length, "#fff1d7", "#bd760a", 2],
  ];
  return (
    <>
      <div className="metrics">
        {stats.map(([ic, title, value, bg, fg, n]) => (
          <button className="metric" key={title} onClick={() => go(n)}>
            <div className="symbol" style={{ "--bg": bg, "--fg": fg }}>
              <Icon name={ic} />
            </div>
            <div>
              <strong>{value}</strong>
              <span>{title}</span>
            </div>
          </button>
        ))}
      </div>
      <div className="layout">
        <MapView visits={visits} selected={idx} choose={choose} />
        <section id="inspect">
          <div className="row">
            <h2>Visit {r.visit}</h2>
            <div>
              <button
                aria-label="Previous"
                onClick={() => choose((idx + 9) % 10)}
              >
                ←
              </button>{" "}
              <button aria-label="Next" onClick={() => choose((idx + 1) % 10)}>
                →
              </button>
            </div>
          </div>
          <div className="row">
            <Badge a={r.action} />
            <span className="sub">
              {slot
                ? slot.technician + " · " + slot.slot + " IST"
                : "No active reservation"}
            </span>
          </div>
          <div className="quote">
            <span className="eyebrow">
              Customer {r.key ? "· Key " + r.key : ""}
            </span>
            {r.text || r.transcript?.[2] || "Awaiting response"}
          </div>
          <div>
            <span className="eyebrow">Decision</span>
            {r.reason || "Call pending."}
            <div className="flow">
              {[
                "Calling",
                r.details && "Detail",
                "Decision",
                r.human && "Human review",
              ]
                .filter(Boolean)
                .map((x) => (
                  <span key={x}>{x}</span>
                ))}
            </div>
          </div>
          {r.transcript && (
            <details>
              <summary>Full transcript</summary>
              {r.transcript.map((x, i) => (
                <p key={i}>{x}</p>
              ))}
            </details>
          )}
          <div className="actions">
            <button onClick={() => go(1)}>
              {offline ? "Replay this call" : "Open simulator"} →
            </button>
          </div>
        </section>
      </div>
    </>
  );
}

function Schedule({ d }) {
  return (
    <div className="grid">
      <section>
        <h2>Technicians · IST</h2>
        <Table
          heads={["Technician", "Time", "Visit", "Status"]}
          rows={d.rows.map((r) => [
            r.technician,
            r.slot,
            r.visit,
            <Badge a={r.status} />,
          ])}
        />
      </section>
      <section>
        <h2>Waiting list</h2>
        <p>{d.waiting.length ? d.waiting.join("  →  ") : "Empty"}</p>
        <h2>Released slots</h2>
        {d.calls
          .filter((c) => c.replacement)
          .map((c) => (
            <p key={c.thread}>
              {c.visit} → <b>{c.replacement}</b> · {c.reason}
            </p>
          ))}
        <p>
          Only confirmed and moved visits are ready for dispatch. Replacements
          need confirmation.
        </p>
        <h2>Do not call</h2>
        <p>{d.blocked.join(", ") || "No suppressions"}</p>
      </section>
    </div>
  );
}

function Evidence({ files, d }) {
  const [tab, setTab] = useState(0);
  const links = JSON.parse(files["links.json"] || "{}");
  const policy = JSON.parse(files["faq.json"]);
  const doc = d.document || JSON.parse(files["mongo.json"] || "null");
  return (
    <>
      <div className="tabs">
        {[
          "Submission",
          "PostgreSQL",
          "MongoDB",
          "Training data",
          "FAQ & prices",
          "Test report",
        ].map((x, i) => (
          <button
            key={i}
            className={i === tab ? "active" : ""}
            onClick={() => setTab(i)}
          >
            {x}
          </button>
        ))}
      </div>
      {tab === 0 && (
        <div className="grid">
          <section>
            <h2>Required scenarios</h2>
            <Table
              heads={["Case", "Latest state"]}
              rows={cases
                .slice(0, 8)
                .map((c) => [
                  c.title,
                  <Badge
                    a={
                      d.calls.find((r) => r.visit === c.visit)?.action ||
                      "booked"
                    }
                  />,
                ])}
            />
          </section>
          <section>
            <h2>V. Hemanth Kumar · Shramii</h2>
            {Object.entries({
              "Source & flow diagram": repo,
              "Narrated demo": offline
                ? repo + "/blob/main/demo.mp4"
                : "/demo.mp4",
              "Integration design": offline
                ? repo + "/blob/main/integration.pdf"
                : "/integration.pdf",
              "Test report": repo + "/blob/main/results.md",
              "Training examples": repo + "/blob/main/samples.jsonl",
              ...links,
            }).map(([k, url]) => (
              <a target="_blank" rel="noreferrer" key={k} href={url}>
                {k} ↗
              </a>
            ))}
          </section>
        </div>
      )}
      {tab === 1 && (
        <div className="grid">
          <section>
            <h2>Seven related tables</h2>
            <pre className="sql">
              {files["schema.sql"]
                .replaceAll("CREATE TABLE IF NOT EXISTS", "CREATE TABLE")
                .replaceAll("\n ", " ")}
            </pre>
          </section>
          <section>
            <h2>Tomorrow by technician</h2>
            <pre>{files["schedule.sql"]}</pre>
            <p>
              Primary key on technician, day and slot. Competing writes run in
              separate transactions.
            </p>
          </section>
        </div>
      )}
      {tab === 2 && (
        <div className="grid">
          <section>
            <h2>Saved call</h2>
            <pre className="mongo">{JSON.stringify(doc, null, 2)}</pre>
          </section>
          <section>
            <h2>Human handoffs</h2>
            <pre>
              use repair_demo
              <br />
              db.calls.find(&#123;human: true&#125;)
            </pre>
            <p>Open reviews: {d.queue.map((q) => q.visit).join(", ")}</p>
          </section>
        </div>
      )}
      {tab === 3 && (
        <section>
          <Table
            heads={[
              "Reply",
              "Intent",
              "Problem",
              "Landmark",
              "Slot",
              "Certainty",
            ]}
            rows={(files["samples.jsonl"] || "")
              .trim()
              .split("\n")
              .filter(Boolean)
              .map((line) => {
                const { input, output: o } = JSON.parse(line);
                return [
                  input,
                  o.intent,
                  o.problem || "—",
                  o.landmark || "—",
                  o.slot || "—",
                  o.certainty,
                ];
              })}
          />
        </section>
      )}
      {tab === 4 && (
        <section>
          <Table
            heads={["Policy", "English", "Hindi"]}
            rows={policy.map((r) => [r.id, r.en, r.hi])}
          />
        </section>
      )}
      {tab === 5 && (
        <pre>
          {files["results.md"] ||
            "Run the integration suite to generate evidence."}
        </pre>
      )}
    </>
  );
}

function App() {
  const [page, go] = useState(0),
    [idx, choose] = useState(5),
    [d, setD] = useState(offline?.state),
    [files, setFiles] = useState(offline?.files),
    [error, setError] = useState("");
  async function refresh() {
    if (!offline) setD(await api("state"));
  }
  useEffect(() => {
    if (!offline) {
      api("evidence")
        .then(setFiles)
        .catch((e) => setError(e.message));
      refresh().catch((e) => setError(e.message));
    }
  }, []);
  if (!d || !files) return <main>{error || "Loading visits…"}</main>;
  const visits = cases
    .slice(0, 10)
    .map(
      (x) =>
        d.calls.find((r) => r.visit === x.visit) || {
          visit: x.visit,
          action: "booked",
        },
    );
  async function send(input, i) {
    if (offline) return offline.replays[i];
    const { visit, key, text, retry } = input;
    const r = await api("calls", { visit, key, text, retry });
    await refresh();
    return r;
  }
  async function resolve(r, resolution) {
    try {
      await api("reviews/" + r.thread, { resolution });
      await refresh();
    } catch (e) {
      setError(e.message);
    }
  }
  return (
    <>
      <header>
        <div className="brand">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="white"
            strokeWidth="2.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M2 10 12 2l10 8M5 10v10h14V10M9 13l2 2 4-4" />
          </svg>
          VisitDesk
        </div>
        <nav>
          {names.map((name, i) => (
            <button
              className={i === page ? "active" : ""}
              key={name}
              onClick={() => go(i)}
            >
              {name}
            </button>
          ))}
        </nav>
        <div className="profile">
          <span>{offline ? "Saved replay" : "Mock data"}</span>
          <i>HK</i>
        </div>
      </header>
      <main>
        <div className="row">
          <div>
            <h1>
              {
                [
                  "Dispatch overview",
                  "Call simulator",
                  "Technician schedule",
                  "Call log",
                  "Human review queue",
                  "Assignment evidence",
                ][page]
              }
            </h1>
            <p className="sub">
              Visits for{" "}
              {new Date(d.day + "T12:00:00").toLocaleDateString("en-GB", {
                weekday: "long",
                day: "numeric",
                month: "long",
                year: "numeric",
              })}{" "}
              · IST · {d.attempts.length} attempts
            </p>
          </div>
          {page === 0 && (
            <button
              className="primary"
              onClick={() => {
                choose(8);
                go(1);
              }}
            >
              <Icon name="phone" />
              Simulate call
            </button>
          )}
        </div>
        {error && <p role="alert">{error}</p>}
        {page === 0 && <Overview {...{ d, choose, idx, go, visits }} />}
        {page === 1 && (
          <Simulator
            start={idx}
            examples={cases}
            send={send}
            offline={!!offline}
            blocked={d.blocked}
          />
        )}
        {page === 2 && <Schedule d={d} />}
        {page === 3 && (
          <section className="panel">
            <Table
              heads={["Visit", "Attempts", "Latest decision", "Reason"]}
              rows={visits.map((r, i) => [
                <button
                  onClick={() => {
                    choose(i);
                    go(0);
                  }}
                >
                  {r.visit} ↗
                </button>,
                d.attempts
                  .filter((x) => x.visit === r.visit)
                  .map((x) => x.keypad || "Silence")
                  .join(" → "),
                <Badge a={r.action} />,
                r.reason,
              ])}
            />
          </section>
        )}
        {page === 4 && (
          <section className="panel">
            {offline && (
              <p>Read-only replay. Use the local server to resume a review.</p>
            )}
            {!d.queue.length && <p>All reviews handled.</p>}
            {d.queue.map((r) => (
              <div key={r.thread} className="reviewrow">
                <span>
                  {r.visit} <Badge a={r.action} />
                </span>
                <span>{r.reason}</span>
                <select
                  aria-label={"Resolve " + r.visit}
                  disabled={!!offline}
                  defaultValue=""
                  onChange={(e) => resolve(r, e.target.value)}
                >
                  <option value="" disabled>
                    Resolve…
                  </option>
                  <option>Reviewed</option>
                  <option>Assigned to specialist</option>
                  <option>Follow-up arranged</option>
                </select>
              </div>
            ))}
          </section>
        )}
        {page === 5 && <Evidence files={files} d={d} />}
      </main>
    </>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
