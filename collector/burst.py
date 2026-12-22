"""İlk 11 penceresi yoğun ölçümü (22 Aralık 2026, gölge — kurala girmez).

Ana toplamanın arasında birkaç dakikada bir çalışır. Maça BURST_FROM_MIN..BURST_TO_MIN dakika
kalan ve Pinnacle eşleşmesi olan maçlar varsa iddaa + Pinnacle oranlarını anlık alır ve
state/burst.json'a yazar. Amaç: ilk 11 açıklanınca Pinnacle oynadığında iddaa'nın kaç dakika
geride kaldığını ve o anki adil fiyata göre artı getirili an olup olmadığını ölçmek.
history.json'a dokunmaz. Hata olursa sessizce çıkar (ana toplamayı asla bozmaz)."""
import sys
from datetime import datetime, timezone

import config as C
import sources
from util import now_ts, load_json, save_json, match_pair

HIST = C.STATE_DIR / "history.json"
CATALOG = C.STATE_DIR / "market_catalog.json"
BURST = C.STATE_DIR / "burst.json"

KEEP_DAYS = 21
WANT = ("MS|", "AU1.5|", "AU2.5|", "AU3.5|")


def targets(hist, ts):
    out = {}
    for mid, m in hist.get("matches", {}).items():
        mins = (m["kickoff"] - ts) / 60
        if C.BURST_TO_MIN <= mins <= C.BURST_FROM_MIN and m.get("pin_id"):
            out[mid] = m
    return out


def run(ts=None, id_events=None, pin_events=None):
    ts = ts or now_ts()
    hist = load_json(HIST, {"matches": {}})
    tg = targets(hist, ts)
    burst = load_json(BURST, {"day": "", "pin_calls": 0, "blocked": False, "matches": {}})
    day = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
    if burst.get("day") != day:
        burst.update(day=day, pin_calls=0, blocked=False)
    # eski kayıtları at
    burst["matches"] = {k: v for k, v in burst["matches"].items() if ts - v["kickoff"] < KEEP_DAYS * 86400}
    if not tg or burst["blocked"] or burst["pin_calls"] >= C.BURST_MAX_PIN_CALLS_DAY:
        save_json(BURST, burst)
        return 0
    if id_events is None:
        id_events = sources.iddaa_events(load_json(CATALOG, {}))
    if pin_events is None:
        burst["pin_calls"] += 1
        try:
            pin_events = sources.pinnacle_events() or []
        except Exception as e:
            if any(c in str(e) for c in ("429", "403", "402")):
                burst["blocked"] = True       # kota/izin sorunu: bugün bir daha deneme
            save_json(BURST, burst)
            return 0
    idx = {str(e["iddaa_id"]): e for e in id_events}
    pin_by_id = {p["pin_id"]: p for p in pin_events}
    n = 0
    for mid, m in tg.items():
        ev = idx.get(mid)
        p = pin_by_id.get(m["pin_id"])
        if p is None and ev:
            cands = [(x, x["home"], x["away"], x["kickoff"]) for x in pin_events if x["league"] == m.get("league")]
            p = match_pair(m["home"], m["away"], m["kickoff"], cands)
        if not ev or not p:
            continue
        rec = burst["matches"].setdefault(mid, {"league": m.get("league"), "home": m["home"],
                                                "away": m["away"], "kickoff": m["kickoff"], "snaps": []})
        io = {k: v for k, v in ev["odds"].items() if k.startswith(WANT)}
        po = {k: v for k, v in p["odds"].items() if k.startswith(WANT)}
        rec["snaps"].append([ts, io, po])
        n += 1
    save_json(BURST, burst)
    return n


if __name__ == "__main__":
    try:
        print(f"[burst] {run()} maç ölçüldü")
    except Exception as e:  # ana döngüyü asla bozma
        print(f"[burst] hata: {str(e)[:160]}", file=sys.stderr)
