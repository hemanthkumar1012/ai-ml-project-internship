const $ = (s) => document.querySelector(s),
  main = $("main");
const names = [
  "Overview",
  "Call simulator",
  "Schedule",
  "Call log",
  "Evidence",
];
let d,
  world,
  current = 5,
  offline = !!window.saved;
const icons = {
  phone: "M6 3H3v4c1 7 7 13 14 14h4v-5l-5-2-2 2a15 15 0 0 1-6-6l2-2-2-5Z",
  users:
    "M8 12A4 4 0 1 0 8 4a4 4 0 0 0 0 8M1 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2M16 4q6 4 0 8M18 14q5 2 4 7",
  alert: "M10 4Q12 1 14 4L22 19Q23 21 20 21H4Q1 21 2 19ZM12 9v5m0 3v.3",
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2",
  in: "M5 12h14M12 5v14",
  out: "M5 12h14",
  reset: "M4 10a8 8 0 1 1 1 7M4 4v6h6",
  turn: "M5 8C-6 18 30 18 19 8M5 15l4 1-2 4M12 3v8",
  motion: "M8 5v14M16 5v14",
  play: "M6 4v16l13-8Z",
};
function icon(k) {
  return (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="' +
    icons[k] +
    '"/></svg>'
  );
}
const dot = (a) =>
  a === "urgent" || a === "opt_out"
    ? "#ed4266"
    : a === "confirmed"
      ? "#0aa57c"
      : a === "cancelled"
        ? "#9392aa"
        : "#f7a52c";
const flow = (r) =>
  '<div class="flow">' +
  [
    "Calling",
    r.details ? "Detail" : "",
    "Decision",
    r.human ? "Human review" : "",
  ]
    .filter(Boolean)
    .map((x) => "<span>" + x + "</span>")
    .join(" › ") +
  "</div>";
function inspect(i) {
  current = (i + 10) % 10;
  const r = d.calls[current],
    slot = d.database.rows.find((x) => x[2] === r.visit);
  document.querySelectorAll(".pin").forEach((p, j) => {
    p.style.setProperty("--dot", dot(d.calls[j].action));
    p.classList.toggle("chosen", j === current);
    p.setAttribute("aria-pressed", j === current);
    p.title = d.calls[j].visit + " · " + d.calls[j].action;
  });
  $("#inspect").innerHTML =
    '<div class="row"><h2>Visit ' +
    r.visit +
    '</h2><div><button aria-label="Previous visit" onclick="inspect(current-1)">←</button> <button aria-label="Next visit" onclick="inspect(current+1)">→</button></div></div>' +
    '<div class="row">' +
    badge(r.action) +
    '<span class="sub">' +
    (slot ? slot[0] + " · " + slot[1].slice(0, 5) + " IST" : "Released to W1") +
    "</span></div>" +
    '<div class="quote"><span class="eyebrow">Customer · ' +
    (r.key ? "Key " + r.key : "No answer") +
    "</span>" +
    (r.text ? "“" + r.text + "”" : r.transcript[2]) +
    "</div>" +
    '<div><span class="eyebrow">Decision</span>' +
    r.reason +
    flow(r) +
    "</div>" +
    "<details><summary>Full transcript</summary>" +
    r.transcript.map((line) => "<p>" + line + "</p>").join("") +
    "</details>" +
    '<div class="actions"><button onclick="show(1,current)">Replay this call →</button></div>';
}
function overview() {
  const stats = [
    ["phone", "Calls logged", d.calls.length, "#eee9ff", "#6744d6", 3],
    [
      "users",
      "Technicians",
      new Set(d.database.rows.map((x) => x[0])).size,
      "#dff6ef",
      "#00816c",
      2,
    ],
    [
      "alert",
      "Human handoffs",
      d.database.queue.length,
      "#ffe8eb",
      "#d2415e",
      3,
    ],
    ["clock", "Still waiting", d.waiting.length, "#fff1d7", "#bd760a", 2],
  ];
  main.innerHTML +=
    '<div class="metrics">' +
    stats
      .map(
        ([ic, title, value, bg, fg, n]) =>
          '<button class="metric" onclick="show(' +
          n +
          "," +
          (ic === "alert" ? 1 : 0) +
          ')"><div class="symbol" style="--bg:' +
          bg +
          ";--fg:" +
          fg +
          '">' +
          icon(ic) +
          "</div><div><strong>" +
          value +
          "</strong><span>" +
          title +
          "</span></div></button>",
      )
      .join("") +
    "</div>" +
    '<div class="layout"><section class="map"><div id="scene"></div><div class="maphead"><h2>Service district</h2><div class="sub">Drag to rotate · Select a visit</div></div><div class="tools">' +
    Object.entries({
      turn: "Rotate",
      out: "Zoom out",
      in: "Zoom in",
      reset: "Reset view",
      motion: "Pause motion",
    })
      .map(
        ([k, t]) =>
          '<button data-key="' +
          k +
          '" title="' +
          t +
          '" aria-label="' +
          t +
          '">' +
          icon(k) +
          "</button>",
      )
      .join("") +
    "</div>" +
    '<div class="legend">' +
    ["Confirmed", "On hold", "Escalated¹", "Cancelled"]
      .map(
        (x, i) =>
          '<span style="--dot:' +
          dot(["confirmed", "review", "urgent", "cancelled"][i]) +
          '">' +
          (i === 2 ? "Urgent / opt-out" : x) +
          "</span>",
      )
      .join("") +
    '</div></section><section id="inspect"></section></div>';
  const host = $("#scene");
  try {
    world = district(host, inspect);
    const motion = $("[data-key=motion]");
    function sync() {
      motion.innerHTML = icon(world.moving() ? "motion" : "play");
      motion.title = world.moving() ? "Pause motion" : "Resume motion";
      motion.setAttribute("aria-label", motion.title);
    }
    sync();
    document.querySelectorAll("[data-key]").forEach(
      (b) =>
        (b.onclick = () => {
          world.control(b.dataset.key);
          sync();
        }),
    );
  } catch (e) {
    host.className = "flat";
    host.replaceChildren();
    $(".tools").remove();
    $(".maphead .sub").textContent = "Visit list · 3D unavailable";
    d.calls.forEach((r, i) => {
      let b = document.createElement("button");
      b.className = "pin";
      b.textContent = r.visit;
      b.onclick = () => inspect(i);
      host.append(b);
    });
  }
  inspect(current);
}
function show(n, index) {
  world?.destroy();
  world = null;
  document
    .querySelectorAll("nav button")
    .forEach((b, i) => (b.className = i === n ? "active" : ""));
  const day = new Date(d.day + "T12:00:00").toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  main.innerHTML =
    '<div class="row"><div><h1>' +
    [
      "Dispatch overview",
      "Call simulator",
      "Technician schedule",
      "Call log",
      "Assignment evidence",
    ][n] +
    '</h1><p class="sub">' +
    day +
    " · " +
    (offline ? "Saved replay" : "Simulated repair visits") +
    " · IST</p></div>" +
    (n === 0
      ? '<button class="primary" onclick="show(1)">' +
        icon("phone") +
        " Simulate call</button>"
      : "") +
    "</div>";
  if (n === 0) overview();
  if (n === 1) simulate(index);
  if (n === 2) legacy(2);
  if (n === 3) {
    let calls = d.calls.filter((r) => (index === 1 ? r.human : true));
    main.innerHTML +=
      '<div class="tabs"><button class="' +
      (index === 1 ? "" : "active") +
      '" onclick="show(3)">All calls</button><button class="' +
      (index === 1 ? "active" : "") +
      '" onclick="show(3,1)">Human queue</button></div><section class="panel">' +
      table(
        ["Visit", "Key", "Outcome", "Decision log"],
        calls.map((c) => [
          '<button onclick="current=' +
            d.calls.indexOf(c) +
            ';show(0)">' +
            c.visit +
            " ↗</button>",
          c.key || "—",
          badge(c.action),
          c.reason,
        ]),
      ) +
      "</section>";
  }
  if (n === 4) {
    let tab = index || 0;
    main.innerHTML +=
      '<div class="tabs">' +
      ["Submission", "PostgreSQL", "MongoDB", "Training data", "FAQ & prices"]
        .map(
          (x, i) =>
            '<button class="' +
            (i === tab ? "active" : "") +
            '" onclick="show(4,' +
            i +
            ')">' +
            x +
            "</button>",
        )
        .join("") +
      "</div>";
    if (tab === 0)
      main.innerHTML += panels(
        "<h2>Review checklist</h2><p>All eight required cases are in the saved run. Select any case to replay it.</p>" +
          table(
            ["Scenario", "Result"],
            d.calls
              .slice(0, 8)
              .map((r, i) => [
                '<button onclick="show(1,' +
                  i +
                  ')">' +
                  [
                    "Wrong key",
                    "No answer",
                    "Changed availability",
                    "Unclear time",
                    "Full slot",
                    "Burning smell",
                    "Unknown cost",
                    "Do not call",
                  ][i] +
                  " ↗</button>",
                badge(r.action),
              ]),
          ),
        "<h2>Project files</h2><p>V. Hemanth Kumar · Shramii AI/ML</p>" +
          Object.entries({
            "Repository & flow diagram": repo,
            "Three-minute demo": offline
              ? repo + "/blob/main/demo.mp4"
              : "/demo.mp4",
            "Integration design": offline
              ? repo + "/blob/main/integration.pdf"
              : "/integration.pdf",
            "LangSmith · successful booking":
              "https://aws.smith.langchain.com/public/bfa29fe0-4b65-4b3b-8365-18efc899d6e5/r",
            "LangSmith · injected timeout":
              "https://aws.smith.langchain.com/public/5d4c8bc9-88a9-459b-a9a2-b90fef70e1f6/r",
            "Run results · JSON": repo + "/blob/main/results.json",
            "10 bilingual samples · JSONL": repo + "/blob/main/samples.jsonl",
          })
            .map(
              ([x, url]) =>
                '<a target="_blank" rel="noopener" href="' +
                url +
                '">' +
                x +
                " ↗</a>",
            )
            .join(""),
      );
    if (tab > 0 && tab < 4) legacy(tab + 2);
    if (tab === 4)
      main.innerHTML +=
        '<section class="panel">' +
        table(
          ["ID", "Questions", "Source answer"],
          JSON.parse(d["faq.json"]).map((x) => [x.id, x.questions, x.answer]),
        ) +
        "</section>";
  }
  window.scrollTo(0, 0);
}
const repo = "https://github.com/hemanthkumar1012/ai-ml-project-internship";
function simulate(index) {
  const examples = d.calls.concat([
    { visit: "V01", key: "1", text: "What is the visit fee?" },
    { visit: "V01", key: "3", text: "Fan broken, near Metro, 4 pm" },
  ]);
  main.innerHTML += panels(
    "<h2>Calling agent</h2><p>" +
      d.calls[0].transcript[0] +
      '</p><label for="pick">Scenario</label><select id="pick">' +
      examples
        .map(
          (c, i) =>
            '<option value="' +
            i +
            '">' +
            c.visit +
            " · " +
            (c.text || c.action) +
            "</option>",
        )
        .join("") +
      '</select><label for="key">Keypad</label><select id="key"><option>1</option><option>2</option><option>3</option><option>7</option><option value="">No answer</option></select><label for="reply">Reply in Hindi or English</label><textarea id="reply" rows="3" placeholder="Issue, landmark, time"></textarea><button id="go">' +
      (offline ? "Play saved result" : "Run graph") +
      ' →</button><p class="sub">' +
      (offline
        ? "Read-only replay. Start server.py for custom calls."
        : "Each run starts from the original schedule. No real calls.") +
      "</p>",
    '<h2>Decision agent</h2><div id="out" aria-live="polite"></div>',
  );
  const pick = $("#pick"),
    key = $("#key"),
    reply = $("#reply"),
    out = $("#out"),
    go = $("#go");
  pick.onchange = () => {
    let row = examples[pick.value];
    key.value = row.key;
    reply.value = row.text;
    out.textContent =
      "Run the scenario to see the decision and structured fields.";
  };
  pick.value = index ?? 8;
  pick.onchange();
  if (offline) key.disabled = reply.disabled = true;
  go.onclick = async () => {
    const row = examples[pick.value],
      input = { visit: row.visit, key: key.value, text: reply.value };
    go.disabled = pick.disabled = key.disabled = reply.disabled = true;
    out.textContent = "Running…";
    try {
      const r = offline
        ? d.replays[pick.value]
        : await fetch("/call", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(input),
          }).then((x) => x.json());
      out.innerHTML = badge(r.action || "error") + flow(r);
      for (const [tag, x] of [
        ["p", r.reason],
        [
          "strong",
          r.human
            ? "Human review"
            : r.source
              ? "Policy " + r.source
              : r.place || r.replacement,
        ],
        ["pre", JSON.stringify(r.details, null, 2)],
      ]) {
        if (x) {
          const el = document.createElement(tag);
          el.textContent = x;
          out.append(el);
        }
      }
      if (r.transcript) {
        let box = document.createElement("details");
        box.innerHTML = "<summary>Conversation</summary>";
        r.transcript.forEach((x) => {
          let el = document.createElement("p");
          el.textContent = x;
          box.append(el);
        });
        out.append(box);
      }
    } catch {
      out.textContent = "Call failed. Check the local server and try again.";
    } finally {
      go.disabled = pick.disabled = false;
      key.disabled = reply.disabled = offline;
    }
  };
  if (index !== undefined) go.click();
}
async function init() {
  d = window.saved || (await fetch("/data").then((r) => r.json()));
  names.forEach((x, i) => {
    let b = document.createElement("button");
    b.textContent = x;
    b.onclick = () => show(i);
    $("nav").append(b);
  });
  show(0);
}

const badge = (x) => '<b class="' + x + '">' + x.replace("_", " ") + "</b>";
const table = (heads, rows) =>
  "<table><tr>" +
  heads.map((h) => "<th>" + h + "</th>").join("") +
  "</tr>" +
  rows
    .map((r) => "<tr>" + r.map((x) => "<td>" + x + "</td>").join("") + "</tr>")
    .join("") +
  "</table>";
const panels = (a, b) =>
  "<div class=grid><section>" +
  a +
  "</section><section>" +
  b +
  "</section></div>";
function legacy(n) {
  let db = d.database;
  if (n === 2)
    main.innerHTML += panels(
      table(
        ["Tech", "Start", "Visit", "State"],
        db.rows.map(([t, s, v, a]) => [t, s.slice(0, 5), v, badge(a)]),
      ),
      "<h2>16:00 · Anu</h2><p>V10 cancelled. W1 was first in the queue and takes this reservation.</p><h2>Waiting list</h2>" +
        d.waiting.map(badge).join(" ") +
        "<p>Only confirmed visits are ready for dispatch. Assigned replacements need confirmation. Other reservations stay on hold.</p><h2>Collision test</h2>" +
        badge("blocked") +
        " " +
        db.duplicate,
    );
  if (n === 3)
    main.innerHTML += panels(
      '<h2>Schema · six tables</h2><pre style="font-size:14px">' +
        d["schema.sql"].replaceAll(
          "CREATE TABLE IF NOT EXISTS",
          "CREATE TABLE",
        ) +
        "</pre>",
      "<h2>Tomorrow by technician</h2><pre>" +
        d["schedule.sql"] +
        "</pre><p>Ten rows returned. Each visit has at most one reservation per day.</p><h2>Duplicate insert · Anu at 09:00</h2><pre>" +
        db.duplicate +
        "</pre>",
    );
  if (n === 4)
    main.innerHTML += panels(
      '<h2>Saved document · calls</h2><pre style="font-size:14px;line-height:1.13">' +
        JSON.stringify(db.document, null, 2).replace(/,\n    /g, ", ") +
        "</pre>",
      "<h2>Find escalations in this run</h2><pre>db.calls.find(" +
        JSON.stringify(db.query, null, 2) +
        ")</pre>" +
        db.queue.map(badge).join(" ") +
        "<p>Match the document ID to the PostgreSQL response ID to reconstruct the decision.</p>",
    );
  if (n === 5)
    main.innerHTML +=
      "<section>" +
      table(
        ["Free text", "Intent", "Problem", "Landmark", "Time"],
        d["samples.jsonl"]
          .trim()
          .split("\n")
          .map((l) => {
            let { input, output: o } = JSON.parse(l);
            return [
              input,
              badge(o.intent),
              o.problem || "—",
              o.landmark || "—",
              o.slot || "—",
            ];
          }),
      ) +
      "</section>";
}
init();
