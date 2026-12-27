import React, { useState } from "react";
import cases from "../cases.json";
import { Badge, Table } from "./ui";
const offline = !!window.saved;
const repo = "https://github.com/hemanthkumar1012/ai-ml-project-internship";
export function Evidence({ files, dashboard }) {
  const [tab, setTab] = useState(0);
  const links = JSON.parse(files["links.json"] || "{}");
  const policy = JSON.parse(files["faq.json"]);
  const doc = dashboard.document || JSON.parse(files["mongo.json"] || "null");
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
                    action={
                      dashboard.calls.find((call) => call.visit === c.visit)
                        ?.action || "booked"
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
            <p>
              Open reviews: {dashboard.queue.map((q) => q.visit).join(", ")}
            </p>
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
            rows={policy.map((entry) => [entry.id, entry.en, entry.hi])}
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
