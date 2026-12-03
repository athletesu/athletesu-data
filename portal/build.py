#!/usr/bin/env python3
"""Build Portal Tracker data + page.

Usage: build.py <raw_dir> <out_dir> [logo_html_file]
raw_dir holds teams.json, p27.json (current cycle), p26.json (last cycle) from CFBD.
Writes out_dir/data.json (what the live page fetches daily) and out_dir/page.html
(GHL custom-code snippet with a snapshot embedded as fallback).
"""
import json, sys, os, datetime

CYCLE, LAST = "2027", "2026"
WIN_OPEN, WIN_CLOSE = "2027-01-02", "2027-01-16"
DATA_URL = os.environ.get("CT_DATA_URL", "__DATA_URL__")
HP = ["QB","RB","WR","TE","OT","IOL","DL","EDGE","LB","CB","S","K","P","LS","ATH"]

raw, out = sys.argv[1], sys.argv[2]
logo = open(sys.argv[3]).read().strip() if len(sys.argv) > 3 else '<div style="font-weight:800;letter-spacing:.08em">ATHLETESU</div>'
here = os.path.dirname(os.path.abspath(__file__))

teams = json.load(open(os.path.join(raw, "teams.json")))
cur = json.load(open(os.path.join(raw, f"p{CYCLE[2:]}.json")))
last = json.load(open(os.path.join(raw, f"p{LAST[2:]}.json")))

T = [[t["school"], t.get("classification") or "", t.get("conference") or "", (t.get("location") or {}).get("state") or ""]
     for t in teams if t.get("classification") in ("fbs", "fcs", "ii", "iii")]
P = [[p.get("firstName") or "", p.get("lastName") or "", p.get("position") or "ATH", p.get("origin") or "",
      p.get("destination") or "", (p.get("transferDate") or "")[:10], p.get("stars") or 0,
      1 if p.get("eligibility") == "Immediate" else 0] for p in cur]
agg = {}
for p in last:
    pos = p.get("position") or "ATH"
    if pos not in HP: pos = "ATH"
    for school, k in ((p.get("origin"), 0), (p.get("destination"), 1)):
        if school:
            agg.setdefault(school, {}).setdefault(pos, [0, 0])[k] += 1
Q = {s: ",".join(f"{v[p][0]}.{v[p][1]}" if p in v else "" for p in HP).rstrip(",") for s, v in agg.items()}

data = {"T": T, "P": P, "Q": Q, "pulled": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
os.makedirs(out, exist_ok=True)
js = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
open(os.path.join(out, "data.json"), "w").write(js)

tpl = open(os.path.join(here, "index-template.html")).read()
page = (tpl.replace("__CLIENT__", "false").replace("__DATA__", js.replace("</", "<\\/")).replace("__DATA_URL__", DATA_URL)
        .replace("__WIN_OPEN__", WIN_OPEN).replace("__WIN_CLOSE__", WIN_CLOSE)
        .replace("__LASTCYCLE__", LAST).replace("__CYCLE__", CYCLE).replace("{{LOGO}}", logo))
open(os.path.join(out, "page.html"), "w").write(page)
# tracker.html: what the GHL loader injects (no gate, no embedded data; fetches data.json)
gate_end = tpl.index("</script>") + len("</script>")
body = tpl[gate_end:]
trk = (body.replace("__CLIENT__", "false").replace("__DATA__", "null").replace("__DATA_URL__", DATA_URL)
       .replace("__WIN_OPEN__", WIN_OPEN).replace("__WIN_CLOSE__", WIN_CLOSE)
       .replace("__LASTCYCLE__", LAST).replace("__CYCLE__", CYCLE).replace("{{LOGO}}", '<span id="ct-logo-slot"></span>'))
open(os.path.join(out, "tracker.html"), "w").write(trk)
# tracker-clients.html: same tracker for paying clients — no apply CTAs, no gate
import re
cli = (body.replace("__CLIENT__", "true").replace("__DATA__", "null").replace("__DATA_URL__", DATA_URL)
       .replace("__WIN_OPEN__", WIN_OPEN).replace("__WIN_CLOSE__", WIN_CLOSE).replace("__LASTCYCLE__", LAST)
       .replace("__CYCLE__", CYCLE).replace("{{LOGO}}", '<span id="ct-logo-slot"></span>'))
cli = re.sub(r'\n  <div class="aumc">.*?</div>\n', '\n', cli, flags=re.S)
cli = re.sub(r'\n  <details class="me".*?</details>\n', '\n', cli, flags=re.S)
cli = cli.replace('\n  <div class="window" id="ct-window"></div>\n', '\n')
cli = cli.replace("Open a school to see who left and copy a 3-line email to their position coach.", "Open a school to see who left and how to reach that school's position coach, coordinator and recruiting staff.")
cli = cli.replace('<p class="credit">', '<p class="credit">Built for AthletesU clients. ', 1)
open(os.path.join(out, "tracker-clients.html"), "w").write(cli)
print(f"teams={len(T)} current={len(P)} lastcycle={len(last)} data={len(js)//1024}KB page={len(page)//1024}KB")
