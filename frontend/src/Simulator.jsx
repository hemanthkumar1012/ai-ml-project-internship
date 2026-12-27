import React, { useState, useEffect, useRef } from "react";
const menu = [
  "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
  "कल की विज़िट के लिए एक, रद्द करने के लिए दो, समय बदलने के लिए तीन दबाएँ।",
];
const ask = [
  "What is the appliance problem, nearby landmark and preferred time slot?",
  "मशीन में क्या समस्या है, पास की पहचान और पसंद का समय बताएं।",
];
const translated = {
  confirmed: "बुकिंग पक्की है।",
  cancelled: "बुकिंग रद्द है।",
  away: "पुराना समय खाली किया गया है। हमारी टीम मदद करेगी।",
  urgent:
    "उपकरण का इस्तेमाल बंद करें। सुरक्षित हो तभी स्विच बंद करके प्लग निकालें। धुआं या आग हो तो बाहर जाएं और आपातकालीन सेवा को बुलाएं।",
  review: "हमारी टीम आपकी मदद करेगी।",
  moved: "समय बदल गया है।",
  opt_out: "हम दोबारा कॉल नहीं करेंगे।",
  pending: "उत्तर नहीं मिला।",
  invalid: "गलत कुंजी। हमारी टीम मदद करेगी।",
  blocked: "कॉल बंद है।",
};

export function Result({ r }) {
  return (
    <div id="out" aria-live="polite">
      <b className={r.action}>{r.action}</b>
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
      <p>{r.reason}</p>
      <strong>{r.place || r.resolution || r.model}</strong>
      {r.details && <pre>{JSON.stringify(r.details, null, 2)}</pre>}
      <details>
        <summary>
          Transcript · {r.attempt} attempt(s)
        </summary>
        {r.transcript?.map((x, i) => (
          <p key={i}>{x}</p>
        ))}
      </details>
    </div>
  );
}

export function Simulator({ start, examples, send, offline, blocked, held = [] }) {
  const [index, setIndex] = useState(start),
    [input, setInput] = useState(examples[start]);
  const [hi, setHi] = useState(0),
    [audio, setAudio] = useState(false),
    [status, setStatus] = useState("");
  const [result, setResult] = useState(null),
    [busy, setBusy] = useState(false);
  const mic = useRef(null),
    lang = hi ? "hi-IN" : "en-IN",
    pending = held.includes(input.visit) && !offline,
    stop = pending || (blocked.includes(input.visit) && !offline);
  const valid = ["1", "3"].includes(input.key),
    bad = !["1", "2", "3"].includes(input.key);
  const patch = (data) => {
    setInput((prev) => ({ ...prev, ...data }));
    setResult(null);
  };
  useEffect(
    () => () => {
      mic.current?.abort();
      window.speechSynthesis?.cancel();
    },
    [],
  );
  function speak(text) {
    if (!window.speechSynthesis)
      return setStatus("Speech output unavailable. Read the prompt below.");
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang;
    const voice = speechSynthesis.getVoices().find((v) => v.lang === lang);
    if (voice) u.voice = voice;
    u.onerror = () => setStatus("Voice unavailable. Use the displayed text.");
    speechSynthesis.speak(u);
  }
  function listen() {
    const ASR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!ASR)
      return setStatus("Speech input unavailable. Type your reply instead.");
    const s = new ASR();
    mic.current = s;
    s.lang = lang;
    s.interimResults = false;
    s.onresult = (e) => {
      patch({ text: e.results[0][0].transcript });
      setStatus("Review the text before submitting.");
    };
    s.onerror = (e) =>
      setStatus("Microphone: " + e.error + ". Type your reply instead.");
    s.onstart = () => setStatus("Listening…");
    s.onend = () =>
      setStatus((old) => (old === "Listening…" ? "No speech detected." : old));
    try {
      s.start();
    } catch {
      setStatus("Unable to start microphone.");
    }
  }
  async function run() {
    setBusy(true);
    setStatus("");
    try {
      const r = await send(input, index);
      setResult(r);
      if (audio) speak(hi ? [translated[r.action] || r.reason, r.faq].filter(Boolean).join(" ") : r.reason);
    } catch (e) {
      setStatus(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="layout phonegrid">
      <section>
        <div className="row">
          <h2>Calling agent</h2>
          <select
            aria-label="Language"
            className="compact"
            value={hi}
            onChange={(e) => setHi(+e.target.value)}
          >
            <option value="0">English · IN</option>
            <option value="1">हिन्दी · IN</option>
          </select>
        </div>
        <select
          aria-label="Scenario"
          id="pick"
          value={index}
          disabled={busy}
          onChange={(e) => {
            let n = +e.target.value;
            setIndex(n);
            setInput(examples[n]);
            setResult(null);
            setStatus("");
          }}
        >
          {examples.map((x, i) => (
            <option key={i} value={i}>
              {x.visit} · {x.title}
            </option>
          ))}
        </select>
        <p>
          {pending ? "Calls paused pending contact window review." : stop ? "This customer has opted out. Calls are blocked." : menu[hi]}
        </p>
        <div className="dial">
          <div className="pad">
            {"123456789*0#".split("").map((k) => (
              <button
                key={k}
                aria-pressed={input.key === k}
                disabled={offline || stop || busy}
                onClick={() => {
                  patch({ key: k, retry: k });
                  if (audio)
                    speak(
                      ["1", "3"].includes(k)
                        ? ask[hi]
                        : k === "2"
                          ? hi
                            ? "रद्द करें"
                            : "Cancel"
                          : menu[hi],
                    );
                }}
              >
                {k}
              </button>
            ))}
          </div>
          <div className="controls">
            <button
              disabled={offline || stop}
              className={input.key === "" ? "active" : ""}
              onClick={() => patch({ key: "", retry: "" })}
            >
              No answer
            </button>
            <button
              disabled={stop}
              onClick={() => {
                setAudio(!audio);
                if (!audio) speak(menu[hi]);
                else window.speechSynthesis?.cancel();
              }}
            >
              {audio ? "Mute prompts" : "▶ Speak menu"}
            </button>
            <button disabled={offline || stop || busy} onClick={listen}>
              ◉ Speak reply
            </button>
            {bad && (
              <label>
                Retry
                <select
                  aria-label="Retry"
                  disabled={offline}
                  value={input.retry ?? input.key}
                  onChange={(e) => patch({ retry: e.target.value })}
                >
                  {["", "1", "2", "3", input.key]
                    .filter((k, i, a) => a.indexOf(k) === i)
                    .map((k) => (
                      <option key={k} value={k}>
                        {k || "No answer"}
                      </option>
                    ))}
                </select>
              </label>
            )}
          </div>
        </div>
        <div className="sub">
          {valid || (bad && ["1", "3"].includes(input.retry))
            ? ask[hi]
            : "One automatic retry for silence or invalid input."}
        </div>
        <textarea
          aria-label="Reply"
          rows="2"
          disabled={offline || stop || busy}
          value={input.text}
          onChange={(e) => patch({ text: e.target.value })}
        />
        <button id="go" disabled={busy || stop} onClick={run}>
          {busy ? "Running…" : offline ? "Play saved call" : "Run graph →"}
        </button>
        <p role="status">{status}</p>
      </section>
      <section>
        <h2>Decision agent</h2>
        {result ? (
          <Result r={result} />
        ) : (
          <>
            <p>
              {offline
                ? "Saved mock outcomes. Start the local app to change inputs."
                : "The graph records attempts and updates the mock schedule. Select a keypad response to begin."}
            </p>
            <div className="quote">
              1 · Confirm
              <br />2 · Cancel
              <br />3 · Reschedule
            </div>
            <p className="sub">
              Use mock replies only. Speech recognition may use a browser
              service. No phone numbers are dialled.
            </p>
          </>
        )}
      </section>
    </div>
  );
}
