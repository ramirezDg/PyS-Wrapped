"""Regenerates ../index.html from data.json + template.html.
Full refresh: python fetch.py && python build_data.py && python build.py
"""
import json, pathlib
here = pathlib.Path(__file__).parent
data = json.loads((here / "data.json").read_text(encoding="utf-8"))
for k in ("topReq","others"):
    data["tickets"].pop(k, None)  # keep client names out of the public page
html = (here / "template.html").read_text(encoding="utf-8")
out = html.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
(here.parent / "index.html").write_text(out, encoding="utf-8")
print("index.html written", len(out) // 1024, "KB")
