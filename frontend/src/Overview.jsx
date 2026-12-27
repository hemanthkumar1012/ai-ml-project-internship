import React from "react";
import { MapView, Icon } from "./Map";
import { Badge } from "./ui";
const offline = !!window.saved;
export function Overview({ dashboard, choose, selectedIndex, go, visits }) {
  const call = visits[selectedIndex],
    slot = dashboard.rows.find((x) => x.visit === call.visit);
  const stats = [
    [
      "phone",
      "Customers called",
      new Set(dashboard.attempts.map((a) => a.visit)).size,
      "#eee9ff",
      "#6744d6",
      3,
    ],
    ["users", "Technicians", 3, "#dff6ef", "#00816c", 2],
    ["alert", "Open reviews", dashboard.queue.length, "#ffe8eb", "#d2415e", 4],
    [
      "clock",
      "Still waiting",
      dashboard.waiting.length,
      "#fff1d7",
      "#bd760a",
      2,
    ],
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
        <MapView visits={visits} selected={selectedIndex} choose={choose} />
        <section id="inspect">
          <div className="row">
            <h2>Visit {call.visit}</h2>
            <div>
              <button
                aria-label="Previous"
                onClick={() => choose((selectedIndex + 9) % 10)}
              >
                ←
              </button>{" "}
              <button
                aria-label="Next"
                onClick={() => choose((selectedIndex + 1) % 10)}
              >
                →
              </button>
            </div>
          </div>
          <div className="row">
            <Badge action={call.action} />
            <span className="sub">
              {slot
                ? slot.technician + " · " + slot.slot + " IST"
                : "No active reservation"}
            </span>
          </div>
          <div className="quote">
            <span className="eyebrow">
              Customer {call.key ? "· Key " + call.key : ""}
            </span>
            {call.text || call.transcript?.[2] || "Awaiting response"}
          </div>
          <div>
            <span className="eyebrow">Decision</span>
            {call.reason || "Call pending."}
            <div className="flow">
              {[
                "Calling",
                call.details && "Detail",
                "Decision",
                call.human && "Human review",
              ]
                .filter(Boolean)
                .map((x) => (
                  <span key={x}>{x}</span>
                ))}
            </div>
          </div>
          {call.transcript && (
            <details>
              <summary>Full transcript</summary>
              {call.transcript.map((x, i) => (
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
