import json, os, time, urllib.request, urllib.parse, urllib.error
KEY = os.environ["ODDSPAPI_KEY"].strip()
B = "https://api.oddspapi.io/v4"
out = []
def get(path, params):
    p = dict(params); p["apiKey"] = KEY
    url = f"{B}/{path}?" + urllib.parse.urlencode(p)
    try:
        with urllib.request.urlopen(url, timeout=40) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:600]
fx = json.load(open("state/op_fixtures.json"))
now = time.time()
fids = [f for v in fx.values() for f in v["list"] if f["kickoff"] > now + 3600][:1]
f = fids[0]
out.append(f"fixture {f['home']} - {f['away']} {f['fid']}")
for path, params in [("odds", {"fixtureId": f["fid"], "bookmakers": "pinnacle,singbet,sbobet"}),
                     ("historical-odds", {"fixtureId": f["fid"], "bookmakers": "singbet"})]:
    st, body = get(path, params)
    body = body.replace(KEY, "***")
    out.append(f"== {path}: HTTP {st}")
    try:
        j = json.loads(body)
        bks = j.get("bookmakers") or j.get("bookmakerOdds") or {}
        out.append("error: " + str(j.get("error"))[:300])
        out.append("keys: " + ",".join(list(j)[:20]))
        out.append("bookmakers: " + ",".join(bks))
        for bk, v in bks.items():
            out.append(f"{bk} keys: " + ",".join(list(v)[:15]))
            mk = v.get("markets") or {}
            out.append(f"{bk} markets: " + ",".join(list(mk)[:30]))
            out.append(f"{bk} 101: " + json.dumps(mk.get("101"))[:900])
    except Exception:
        out.append(body[:600])
open("probe/out.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
