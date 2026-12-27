"""Bundle mock data, rendered examples and local assets into one browser file."""
import json
from demo import ROOT, call


def export():
    data = json.loads((ROOT / "results.json").read_text(encoding="utf8"))
    for filename in ("schema.sql", "schedule.sql", "samples.jsonl", "faq.json"):
        data[filename] = (ROOT / filename).read_text(encoding="utf8")
    data["replays"] = [
        call(int(row["visit"][1:]), row["key"], row["text"]) for row in data["calls"]
    ] + [
        call(1, "1", "What is the visit fee?"),
        call(1, "3", "Fan broken, near Metro, 4 pm"),
    ]
    html = (ROOT / "index.html").read_text(encoding="utf8")
    css = (ROOT / "desk.css").read_text(encoding="utf8")
    html = html.replace('<link rel="stylesheet" href="desk.css">', f"<style>{css}</style>")
    payload = json.dumps(data).replace("<", r"\u003c")
    html = html.replace("<main>", f"<script>window.saved={payload}</script><main>")
    for name in ("three.min.js", "district.js", "desk.js"):
        script = (ROOT / name).read_text(encoding="utf8").replace("</script>", r"<\/script>")
        html = html.replace(f'<script src="{name}"></script>', f"<script>{script}\n</script>")
    license_text = (ROOT / "THREE-LICENSE.txt").read_text(encoding="utf8")
    html = html.replace("<head>", "<head><!-- Three.js\n" + license_text + "\n-->")
    (ROOT / "VisitDesk.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    export()
