import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { Icon } from "./Map";
import { Overview } from "./Overview";
import { Evidence } from "./Evidence";
import { Badge, Table } from "./ui";
import { Simulator } from "./Simulator";
import cases from "../cases.json";
import "./style.css";

const offline = window.saved;
const names = [
  "Overview",
  "Call simulator",
  "Schedule",
  "Call log",
  "Reviews",
  "Evidence",
];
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
function Schedule({ dashboard }) {
  return (
    <div className="grid">
      <section>
        <h2>Technicians · IST</h2>
        <Table
          heads={["Technician", "Time", "Visit", "Status"]}
          rows={dashboard.rows.map((booking) => [
            booking.technician,
            booking.slot,
            booking.visit,
            <Badge action={booking.status} />,
          ])}
        />
      </section>
      <section>
        <h2>Waiting list</h2>
        <p>
          {dashboard.waiting.length ? dashboard.waiting.join("  →  ") : "Empty"}
        </p>
        <h2>Released slots</h2>
        {dashboard.calls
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
        {!!dashboard.held?.length && <p>Contact window pending · {dashboard.held.join(", ")}</p>}
        <h2>Do not call</h2>
        <p>{dashboard.blocked.join(", ") || "No suppressions"}</p>
      </section>
    </div>
  );
}

function App() {
  const [page, go] = useState(0),
    [selectedIndex, choose] = useState(5),
    [dashboard, setDashboard] = useState(offline?.state),
    [files, setFiles] = useState(offline?.files),
    [error, setError] = useState("");
  async function refresh() {
    if (!offline) setDashboard(await api("state"));
  }
  useEffect(() => {
    if (!offline) {
      api("evidence")
        .then(setFiles)
        .catch((e) => setError(e.message));
      refresh().catch((e) => setError(e.message));
    }
  }, []);
  if (!dashboard || !files) return <main>{error || "Loading visits…"}</main>;
  const visits = cases.slice(0, 10).map(
    (x) =>
      dashboard.calls.find((call) => call.visit === x.visit) || {
        visit: x.visit,
        action: "booked",
      },
  );
  async function send(input, i) {
    if (offline) return offline.replays[i];
    const { visit, key, text, retry } = input;
    const call = await api("calls", { visit, key, text, retry });
    await refresh();
    return call;
  }
  async function resolve(call, resolution) {
    try {
      await api("reviews/" + call.thread, { resolution });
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
              {new Date(dashboard.day + "T12:00:00").toLocaleDateString(
                "en-GB",
                {
                  weekday: "long",
                  day: "numeric",
                  month: "long",
                  year: "numeric",
                },
              )}{" "}
              · IST · {dashboard.attempts.length} attempts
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
        {page === 0 && (
          <Overview {...{ dashboard, choose, selectedIndex, go, visits }} />
        )}
        {page === 1 && (
          <Simulator
            start={selectedIndex}
            examples={cases}
            send={send}
            offline={!!offline}
            held={dashboard.held} blocked={dashboard.blocked}
          />
        )}
        {page === 2 && <Schedule dashboard={dashboard} />}
        {page === 3 && (
          <section className="panel">
            <Table
              heads={["Visit", "Attempts", "Latest decision", "Reason"]}
              rows={visits.map((call, i) => [
                <button
                  onClick={() => {
                    choose(i);
                    go(0);
                  }}
                >
                  {call.visit} ↗
                </button>,
                dashboard.attempts
                  .filter((x) => x.visit === call.visit)
                  .map((x) => x.keypad || "Silence")
                  .join(" → "),
                <Badge action={call.action} />,
                call.reason,
              ])}
            />
          </section>
        )}
        {page === 4 && (
          <section className="panel">
            {offline && (
              <p>Read-only replay. Use the local server to resume a review.</p>
            )}
            {!dashboard.queue.length && <p>All reviews handled.</p>}
            {dashboard.queue.map((call) => (
              <div key={call.thread} className="reviewrow">
                <span>
                  {call.visit} <Badge action={call.action} />
                </span>
                <span>{call.reason}</span>
                <select
                  aria-label={"Resolve " + call.visit}
                  disabled={!!offline}
                  defaultValue=""
                  onChange={(e) => resolve(call, e.target.value)}
                >
                  <option value="" disabled>
                    Resolve…
                  </option>
                  {!call.hold && <option>Reviewed</option>}
                  {!call.hold && <option>Assigned to specialist</option>}
                  <option>Follow-up arranged</option>
                </select>
              </div>
            ))}
          </section>
        )}
        {page === 5 && <Evidence files={files} dashboard={dashboard} />}
      </main>
    </>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
