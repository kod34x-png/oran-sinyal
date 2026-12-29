"""GEÇİCİ (29 Ara 2026): iddaa tüm futbol bülteni × Pinnacle tüm futbol — az takip edilen liglerde değer var mı?
Sonuç anahtarsız tmpscan/out.json'a yazılır. İş bitince silinecek."""
import sys, json, time
sys.path.insert(0, "collector")
import config as C
from util import http_json, match_pair
from markets import family_of, market_key, canon_outcome

def iddaa_all():
    names = {}
    try:
        for k, v in http_json(f"{C.IDDAA_BASE}/get_market_config")["data"]["m"].items():
            if isinstance(v, dict): names[str(k)] = v.get("n") or ""
    except Exception as e: print("cfg", e)
    comps = {}
    for c in http_json(f"{C.IDDAA_BASE}/competitions").get("data", []):
        if str(c.get("si")) == "1": comps[c.get("i")] = c.get("n")
    raw = http_json(f"{C.IDDAA_BASE}/events", {"st": 1, "type": 0, "version": 0})
    out = []
    for ev in raw.get("data", {}).get("events", []):
        if ev.get("il"): continue
        odds = {}
        for m in ev.get("m", []) or []:
            t, st, sov = m.get("t"), m.get("st"), m.get("sov")
            outs = m.get("o") or []
            fam = family_of(t, st, sov, names.get(f"{t}_{st}", ""), [o.get("n", "") for o in outs])
            if not fam or fam[0] not in ("MS", "AU"): continue
            mk = market_key(*fam)
            if fam[0] == "AU" and fam[1] not in (1.5, 2.5, 3.5): continue
            for o in outs:
                if o.get("odd") and o["odd"] > 1: odds[f"{mk}|{canon_outcome(fam[0], o.get('n',''))}"] = float(o["odd"])
        out.append({"comp": comps.get(ev.get("ci"), str(ev.get("ci"))), "home": ev.get("hn"), "away": ev.get("an"),
                    "kickoff": int(ev.get("d") or 0), "odds": odds})
    return out

def pin_all():
    raw = http_json(f"{C.PINNWIRE_BASE}/kit/v1/prematch/fixtures", {"sport_id": 1}, headers={"x-api-key": C.PINNWIRE_KEY})
    items = raw if isinstance(raw, list) else (raw.get("events") or raw.get("data") or raw.get("fixtures") or [])
    if isinstance(items, dict): items = items.get("events") or items.get("fixtures") or list(items.values())
    from util import parse_iso
    out = []
    for ev in items:
        p0 = (ev.get("periods") or {}).get("num_0") or {}
        ml = p0.get("money_line") or {}
        odds = {}
        for side, oc in (("home","1"),("draw","X"),("away","2")):
            if ml.get(side): odds[f"MS|{oc}"] = float(ml[side])
        for pts, tot in (p0.get("totals") or {}).items():
            try: line = float(tot.get("points", pts))
            except Exception: continue
            if line in (1.5,2.5,3.5) and tot.get("over") and tot.get("under"):
                odds[f"AU{line:g}|Üst"] = float(tot["over"]); odds[f"AU{line:g}|Alt"] = float(tot["under"])
        try: k = parse_iso(ev["starts"])
        except Exception: continue
        out.append({"league": ev.get("league_name"), "home": ev.get("home"), "away": ev.get("away"), "kickoff": k,
                    "odds": odds, "max": (ml.get("max") if isinstance(ml, dict) else None)})
    return out

GR = {"MS": ["MS|1","MS|X","MS|2"], **{f"AU{l}": [f"AU{l}|Alt", f"AU{l}|Üst"] for l in ("1.5","2.5","3.5")}}
snaps = []
for s in range(3):
    t = int(time.time())
    try:
        idd, pin = iddaa_all(), pin_all()
    except Exception as e:
        snaps.append({"t": t, "err": str(e)[:200]}); time.sleep(600); continue
    cands = [(p, p["home"], p["away"], p["kickoff"]) for p in pin]
    rows = []
    for e in idd:
        if e["kickoff"] < t: continue
        p = match_pair(e["home"], e["away"], e["kickoff"], cands, window_h=2, min_score=1.6)
        if not p: continue
        for g, ks in GR.items():
            if not all(k in p["odds"] for k in ks): continue
            inv = [1/p["odds"][k] for k in ks]; S = sum(inv)
            pay_i = sum(1/e["odds"][k] for k in ks) if all(k in e["odds"] for k in ks) else None
            for k, iv in zip(ks, inv):
                if k in e["odds"]:
                    rows.append([e["comp"], p["league"], e["home"], e["away"], round((e["kickoff"]-t)/3600,1), k,
                                 e["odds"][k], p["odds"][k], round(iv/S,4), round(e["odds"][k]*iv/S-1,4),
                                 round(pay_i,4) if pay_i else None, p["max"]])
    snaps.append({"t": t, "n_iddaa": len(idd), "n_pin": len(pin), "rows": rows})
    print(s, len(idd), len(pin), len(rows))
    if s < 2: time.sleep(900)
json.dump(snaps, open("tmpscan/out.json", "w"), ensure_ascii=False)
