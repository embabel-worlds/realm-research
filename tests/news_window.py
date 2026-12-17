#!/usr/bin/env python3
"""How recent the news is must be said in the query, and reach Brave: checked against a stand-in Brave.

No request leaves this machine. The script serves a stand-in for Brave's /news/search on PORT and asks an
appliance, on which a COPY of this realm is installed with the server URL in apis/brave.yaml pointed at
http://<this host>:PORT/res/v1 and its key taken from a variable holding any text.

  APPLIANCE=http://127.0.0.1:8060 AUTH=user:pass PORT=3298 python3 tests/news_window.py

What the stand-in assumes about Brave, none of it checked against Brave here: results carry `page_age` as an
ISO timestamp; `freshness` pd, pw, pm and py keep what was published in the last 1, 7, 31 and 365 days; with no
`freshness` every age is returned; results come most relevant first and `count` cuts them.
"""
import base64, datetime, http.server, json, os, sys, threading, urllib.parse, urllib.request

PORT = int(os.environ.get("PORT", "3298"))
APP = os.environ.get("APPLIANCE", "http://127.0.0.1:8060") + "/api/v1"
AUTH = "Basic " + base64.b64encode(os.environ["AUTH"].encode()).decode()
AGES = [400, 3, 200, 0, 32, 8, None, 31, 1, 365, 20, 7, 2, 90]      # in Brave's order of relevance; None is undated
WINDOW = {"pd": 1, "pw": 7, "pm": 31, "py": 365}
asked = []


class Brave(http.server.BaseHTTPRequestHandler):
    log_message = lambda *_: None

    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        asked.append({k: v[0] for k, v in q.items()})
        fresh, today = q.get("freshness", [None])[0], datetime.datetime.now(datetime.timezone.utc).date()
        found = [{"title": f"Article {n} on {q['q'][0]}", "url": f"https://news.example/{q['q'][0]}/{n}", "description": "A stand-in article.",
                  **({} if age is None else {"age": f"{age} days ago", "page_age": (today - datetime.timedelta(days=age)).isoformat() + "T09:00:00"})}
                 for n, age in enumerate(AGES) if fresh is None or (age is not None and age <= WINDOW[fresh])]
        raw = json.dumps({"type": "news", "results": found[: int(q.get("count", ["20"])[0])]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw)))
        self.end_headers(); self.wfile.write(raw)


threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Brave).serve_forever, daemon=True).start()
failures = 0


def news(topic, where=""):
    cypher = f"MATCH (t:ResearchTopic {{name: '{topic}'}})-[:HAS_NEWS]->(n:NewsItem) {where} RETURN n.url AS url, n.ageDays AS ageDays"
    req = urllib.request.Request(f"{APP}/admin/kg/execute", data=json.dumps({"cypher": cypher}).encode(), method="POST", headers={"Authorization": AUTH, "Content-Type": "application/json"})
    got = json.load(urllib.request.urlopen(req))
    if got.get("error"):
        return got["error"][:300]
    return sorted((int(r["url"].rsplit("/", 1)[1]) for r in got.get("rows") or []))


def check(what, want, got):
    global failures
    ok = want == got
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f"\n         want {want}\n         got  {got}"))


top = lambda ages: sorted(n for n, _ in ages[:10])
every = list(enumerate(AGES))
for days, code in ((None, None), (31, "pm"), (7, "pw"), (1, "pd"), (365, "py"), (14, None)):
    topic, before = f"standin-{days or 'any'}", len(asked)
    rows = news(topic, f"WHERE n.ageDays <= {days}" if days else "")
    sent = [a.get("freshness") for a in asked[before:] if a.get("q") == topic]
    if days is None:
        check("no bound: the ten most relevant of any age, undated included", top(every), rows)
    elif code:
        check(f"ageDays <= {days}: the ten most relevant of the last {days} days", top([(n, a) for n, a in every if a is not None and a <= days]), rows)
    else:
        check(f"ageDays <= {days}, not one of Brave's windows: those of the ten most relevant of any age", sorted(n for n, a in every[:10] if a is not None and a <= days), rows)
    check(f"  ...and Brave was asked with freshness {code}", [code], sent)
print("FAILED" if failures else "ALL OK")
sys.exit(1 if failures else 0)
