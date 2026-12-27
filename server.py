"""Loopback-only review console. Runs custom calls in isolated memory."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from demo import ROOT, call


class Console(BaseHTTPRequestHandler):
    def respond(self, data, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data.encode())

    def do_GET(self):
        if self.path == "/":
            self.respond((ROOT / "index.html").read_text(encoding="utf8"), "text/html")
        elif self.path == "/data":
            data = json.loads((ROOT / "results.json").read_text(encoding="utf8"))
            for name in ("schema.sql", "schedule.sql", "samples.jsonl"):
                data[name] = (ROOT / name).read_text(encoding="utf8")
            self.respond(json.dumps(data))
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/call" or self.headers.get("Content-Type") != "application/json":
            return self.send_error(400)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 4096:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            i = int(data["visit"][1:])
            if not 1 <= i <= 10:
                raise ValueError()
            result = call(i, str(data["key"]), str(data["text"]))
            self.respond(json.dumps(result))
        except Exception:
            self.respond('{"reason":"Unable to run call. Check the input and model settings."}', status=400)


if __name__ == "__main__":
    print("VisitDesk at http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Console).serve_forever()
