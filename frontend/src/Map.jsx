import React, { useState, useRef, useEffect } from "react";
import { district } from "./district";
import { icons } from "./icons";
export function Icon({ name }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={icons[name]} />
    </svg>
  );
}
const color = (a) =>
  ["urgent", "opt_out"].includes(a)
    ? "#ed4266"
    : a === "confirmed" || a === "moved"
      ? "#0aa57c"
      : ["away", "cancelled", "booked"].includes(a)
        ? "#9392aa"
        : "#f7a52c";
export function MapView({ visits, selected, choose }) {
  const host = useRef(),
    scene = useRef();
  const [motion, setMotion] = useState(false),
    [flat, setFlat] = useState(false);
  useEffect(() => {
    const el = host.current;
    try {
      scene.current = district(el, choose);
      setMotion(scene.current.moving());
    } catch {
      el.replaceChildren();
      setFlat(true);
    }
    return () => {
      scene.current?.destroy();
      el.replaceChildren();
    };
  }, []);
  useEffect(() => {
    host.current.querySelectorAll(".pin").forEach((p, i) => {
      p.style.setProperty("--dot", color(visits[i].action));
      p.classList.toggle("chosen", selected === i);
      p.setAttribute("aria-pressed", selected === i);
      p.title = visits[i].visit + " · " + visits[i].action;
    });
  }, [selected, visits, flat]);
  return (
    <section className="map">
      <div id="scene" className={flat ? "flat" : ""} ref={host}>
        {flat &&
          visits.map((r, i) => (
            <button className="pin" key={i} onClick={() => choose(i)}>
              {r.visit}
            </button>
          ))}
      </div>
      <div className="maphead">
        <h2>Service district</h2>
        <div className="sub">
          {flat ? "Visit list" : "Drag to rotate · Select a visit"}
        </div>
      </div>
      {!flat && (
        <div className="tools">
          {Object.entries({
            turn: "Rotate",
            out: "Zoom out",
            in: "Zoom in",
            reset: "Reset view",
            motion: motion ? "Pause motion" : "Resume motion",
          }).map(([k, label]) => (
            <button
              key={k}
              title={label}
              aria-label={label}
              onClick={() => {
                scene.current.control(k);
                setMotion(scene.current.moving());
              }}
            >
              <Icon name={k === "motion" && !motion ? "play" : k} />
            </button>
          ))}
        </div>
      )}
      <div className="legend">
        {["Confirmed", "On hold", "Urgent / opt-out", "Other"].map((l, i) => (
          <span
            key={l}
            style={{
              "--dot": color(["confirmed", "review", "urgent", "away"][i]),
            }}
          >
            {l}
          </span>
        ))}
      </div>
    </section>
  );
}
