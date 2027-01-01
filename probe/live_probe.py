"""GEÇİCİ deneme (1 Ocak 2027): canlı (maç içi) iddaa ve Pinnacle oranları. Anahtar yazılmaz."""
import json, os, sys, time, traceback
sys.path.insert(0, "collector")
import config as C
from util import http_get, match_pair
from markets import family_of, canon_outcome, market_key
import sources

KEY = os.environ.get("PINNWIRE_KEY", "")
out = {"probes": [], "rounds": []}

def safe(s):
    return s.replace(KEY, "***") if KEY else s

def shape(x, depth=0):
    if depth > 3: return type(x).__name__
    if isinstance(x, dict):
        return {k: shape(v, depth+1) for k, v in list(x.items())[:12]}
    if isinstance(x, list):
        return [len(x), shape(x[0], depth+1) if x else None]
    return x if isinstance(x, (int, float, bool)) or x is None else str(x)[:40]

def get(url, params=None, pin=False):
    h = {"x-api-key": KEY} if pin else None
    try:
        t = http_get(url, params, h, timeout=40, retries=0)
        return 200, json.loads(t)
    except Exception as e:
        return safe(str(e))[:200], None

# 1) Pinnacle hesap bilgisi (kota harcamaz)
st, me = get(f"{C.PINNWIRE_BASE}/v1/me", pin=True)
if isinstance(me, dict):
    me = {k: v for k, v in me.items() if "key" not in k.lower() and "mail" not in k.lower() and "token" not in k.lower()}
out["probes"].append({"path": "/v1/me", "status": st, "shape": shape(me)})

# 2) canlı uç adayları
pin_live = None; pin_path = None
for path, prm in [("/kit/v1/markets", {"sport_id": 1}), ("/kit/v1/live/fixtures", {"sport_id": 1}),
                  ("/kit/v1/live/markets", {"sport_id": 1}), ("/kit/v1/markets", {"sport": 1})]:
    st, js = get(C.PINNWIRE_BASE + path, prm, pin=True)
    out["probes"].append({"path": path, "params": prm, "status": st, "shape": shape(js)})
    if st == 200 and js:
        pin_live, pin_path = (path, prm), path
        break

# 3) iddaa canlı
names = sources.iddaa_market_config()
for typ in (1, 2):
    st, js = get(f"{C.IDDAA_BASE}/events", {"st": 1, "type": typ, "version": 0})
    evs = (js or {}).get("data", {}).get("events", []) if isinstance(js, dict) else []
    out["probes"].append({"path": f"iddaa events type={typ}", "status": st, "n": len(evs),
                          "live": sum(1 for e in evs if e.get("il")),
                          "sample": shape(evs[0]) if evs else None})

def pin_items(js):
    items = js if isinstance(js, list) else (js.get("events") or js.get("data") or js.get("fixtures") or [])
    if isinstance(items, dict):
        items = items.get("events") or items.get("fixtures") or list(items.values())
    return [e for e in items if isinstance(e, dict)]

def pin_ms(ev):
    p0 = (ev.get("periods") or {}).get("num_0") or {}
    ml = p0.get("money_line") or {}
    o = {}
    for s, k in (("home", "1"), ("draw", "X"), ("away", "2")):
        if ml.get(s): o[k] = float(ml[s])
    return o

def idd_ms(ev):
    for m in ev.get("m", []) or []:
        t, st_, sov = m.get("t"), m.get("st"), m.get("sov")
        outs = m.get("o") or []
        fam = family_of(t, st_, sov, names.get(f"{t}_{st_}", ""), [o.get("n", "") for o in outs])
        if fam and fam[0] == "MS":
            r = {}
            for o in outs:
                if o.get("odd") and o["odd"] > 1:
                    r[canon_outcome("MS", o.get("n", ""))] = float(o["odd"])
            if len(r) == 3: return r
    return None

# 4) eşleştirilmiş canlı ölçüm: 12 tur, dakikada bir
if pin_live:
    for rnd in range(int(os.environ.get("ROUNDS", "12"))):
        ts = int(time.time())
        try:
            st, pj = get(C.PINNWIRE_BASE + pin_live[0], pin_live[1], pin=True)
            _, ij = get(f"{C.IDDAA_BASE}/events", {"st": 1, "type": 1, "version": 0})
            pev = pin_items(pj) if pj else []
            iev = [e for e in ((ij or {}).get("data", {}).get("events", []) or []) if e.get("il")]
            cands = [(p, p.get("home"), p.get("away"), 0) for p in pev]
            rows = []
            for e in iev:
                im = idd_ms(e)
                if not im: continue
                p = match_pair(e.get("hn"), e.get("an"), 0, cands, window_h=10**6)
                if not p: continue
                pm = pin_ms(p)
                if len(pm) != 3: continue
                s = sum(1/v for v in pm.values())
                rows.append({"h": e.get("hn"), "a": e.get("an"), "lg": p.get("league_name"),
                             "idd": im, "pin": pm, "idd_sum": round(sum(1/v for v in im.values()), 4),
                             "pin_sum": round(s, 4),
                             "ev": {k: round(im[k]*(1/pm[k])/s - 1, 4) for k in "1X2"}})
            out["rounds"].append({"ts": ts, "pin_status": st, "pin_n": len(pev), "idd_live": len(iev), "rows": rows})
        except Exception:
            out["rounds"].append({"ts": ts, "err": safe(traceback.format_exc())[-400:]})
        json.dump(out, open("probe/out.json", "w"), ensure_ascii=False, indent=1)
        time.sleep(60)
json.dump(out, open("probe/out.json", "w"), ensure_ascii=False, indent=1)
print("bitti")
