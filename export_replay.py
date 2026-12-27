"""Rebuild the reproducible offline console from Vite and the saved demo report."""
import json
import re
from config import ROOT


def export():
    dist=ROOT/"dist"
    bundle=json.loads((ROOT/"results.json").read_text(encoding="utf8"))
    extra=json.loads((ROOT/"extra.json").read_text(encoding="utf8"))
    names=["schema.sql","schedule.sql","samples.jsonl","faq.json","results.md","mongo.json","links.json"]
    files={n:(ROOT/n).read_text(encoding="utf8") for n in names}
    payload=dict(state=bundle["state"],replays=bundle["results"]+extra,files=files)
    data=json.dumps(payload).replace("<",r"\u003c")
    def script(path):
        return path.read_text(encoding="utf8").replace("</script>",r"<\/script>")
    css=next((dist/"assets").glob("*.css")).read_text(encoding="utf8")
    js=script(next((dist/"assets").glob("*.js")))
    three=script(dist/"three.min.js")
    license_text=(ROOT/"THREE-LICENSE.txt").read_text()
    html=f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>VisitDesk | Saved replay</title><!-- {license_text} --><style>{css}</style></head>
    <body><div id="root"></div><script>window.saved={data}</script>
    <script>{three}</script><script type="module">{js}</script></body></html>"""
    (ROOT/"VisitDesk.html").write_text(html,encoding="utf8")


if __name__=="__main__":
    export()
