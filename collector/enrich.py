"""Sinyal onayları ve kapanış testi.

- Polymarket: maç başı gerçek para hacmi. Son 24 saatte yeni paranın çoğu bu tarafa mı gitti?
- Asya (Singbet/SBOBet, OddsPapi üzerinden): keskin Asya şirketleri de aynı yönde düştü mü?
  Ayrıca Pinnacle'ın GERÇEK açılış oranı.
- Kapanış testi (CLV): sinyal ilk çıktığındaki oran, kapanışa kadar düşmeye devam etti mi?

Onaylar sinyal gücünü otomatik değiştirmez; karne hangi onayın işe yaradığını ölçer.
"""
from datetime import datetime, timezone

import config as C
from util import now_ts, load_json, save_json

QUOTA = C.STATE_DIR / "quota.json"


# ---------------- Polymarket ----------------
def pm_append(m, pm, ts):
    src = m.setdefault("src", {})
    pr, vo = src.setdefault("pm", {}), src.setdefault("pmv", {})
    for oc in ("1", "X", "2"):
        k = f"MS|{oc}"
        for store, val in ((pr, pm["prices"].get(oc)), (vo, pm["volumes"].get(oc))):
            if val is None:
                continue
            s = store.setdefault(k, [])
            if not s or s[-1][1] != val:
                s.append([ts, val])
    m["pm_total"] = pm["total_volume"]


def _at(series, ts):
    before = [p for p in series if p[0] <= ts]
    return before[-1][1] if before else (series[0][1] if series else None)


def pm_info(m, key, now):
    if not key.startswith("MS|"):
        return None
    pr = (m.get("src", {}).get("pm") or {}).get(key)
    vols = m.get("src", {}).get("pmv") or {}
    if not pr or not vols:
        return None
    ref = now - 24 * 3600
    new = {k: (s[-1][1] - (_at(s, ref) or 0)) for k, s in vols.items() if s}
    tot_new = sum(max(v, 0) for v in new.values())
    mine = max(new.get(key, 0), 0)
    share = (mine / tot_new) if tot_new > 0 else 0.0
    p0, p1 = pr[0][1], pr[-1][1]
    confirm = tot_new >= C.PM_MIN_NEW_VOLUME and share >= C.PM_CONFIRM_SHARE and (p1 - p0) >= 0
    if (p1 - p0) >= C.PM_CONFIRM_PRICE and share >= C.PM_CONFIRM_SHARE:
        confirm = True
    return {"p_from": round(p0, 3), "p_to": round(p1, 3), "new_vol": round(mine),
            "new_total": round(tot_new), "share": round(share, 2),
            "total_vol": round(m.get("pm_total") or 0), "confirm": bool(confirm)}


# ---------------- OddsPapi bütçesi ----------------
def quota_load():
    q = load_json(QUOTA, {})
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if q.get("month") != month:
        q = {"month": month, "used": 0}
    if q.get("day") != day:
        q["day"], q["hist_today"] = day, 0
    return q


def quota_ok(q, hist=False):
    if q["used"] >= C.ODDSPAPI_MONTHLY_CAP:
        return False
    if hist and q["hist_today"] >= C.ODDSPAPI_DAILY_HIST:
        return False
    return True


def quota_use(q, hist=False):
    q["used"] += 1
    if hist:
        q["hist_today"] += 1


def quota_save(q):
    save_json(QUOTA, q, pretty=True)


# ---------------- Asya onayı ----------------
def asia_info(m, key):
    op = m.get("op") or {}
    hist = op.get("hist")
    if not hist or not key.startswith("MS|"):
        return None
    oc = key.split("|")[1]
    books = {}
    for bk in ("pinnacle",) + tuple(C.ASIA_BOOKS):
        s = (hist.get(bk) or {}).get(oc)
        if s and len(s) >= 1:
            o, c = s[0][1], s[-1][1]
            books[bk] = {"open": o, "cur": c, "drop": round((o - c) / o, 4) if o else 0}
    if not books:
        return None
    asia = [books[b]["drop"] for b in C.ASIA_BOOKS if b in books]
    return {"books": books, "fetched": op.get("fetched"),
            "confirm": bool(asia) and max(asia) >= C.ASIA_CONFIRM_DROP}


def _price_at(series, t):
    """series: [[ts, price], ...] sıralı. t anındaki son fiyat (yoksa ilk fiyat)."""
    last = None
    for ts_, pr in series:
        if ts_ <= t:
            last = pr
        else:
            break
    return last if last is not None else (series[0][1] if series else None)


def asia_at(hist, s, first_ts, lock_ts):
    """Karne alanları: sinyalin ilk görüldüğü andan kilit anına kadar Asya şirketlerinde düşüş."""
    if not hist or s["market"] != "MS":
        return {"asia": None, "asia_drop": None}
    oc = s["pick"]
    t0 = first_ts or lock_ts - 6 * 3600
    drops = []
    for bk in C.ASIA_BOOKS:
        ser = (hist.get(bk) or {}).get(oc)
        if not ser:
            continue
        a, b = _price_at(ser, t0), _price_at(ser, lock_ts)
        if a and b:
            drops.append((a - b) / a)
    if not drops:
        return {"asia": None, "asia_drop": None}
    d = max(drops)
    return {"asia": d >= C.ASIA_CONFIRM_DROP, "asia_drop": round(d, 4)}


# ---------------- Kapanış testi ----------------
def remember_first(m, sigs, ts):
    fs = m.setdefault("first_sig", {})
    for s in sigs:
        k = f"{s['market']}|{s['pick']}"
        if k not in fs:
            fs[k] = {"ts": ts, "iddaa": s["iddaa"]["cur"],
                     "pin": (s.get("pin") or {}).get("cur"), "level": s["level"]}


def clv(m, s):
    fs = (m.get("first_sig") or {}).get(f"{s['market']}|{s['pick']}")
    if not fs:
        return None
    if fs.get("pin") and s.get("pin"):
        a, b, src = fs["pin"], s["pin"]["cur"], "Pinnacle"
    else:
        a, b, src = fs["iddaa"], s["iddaa"]["cur"], "iddaa"
    if not a or not b:
        return None
    return {"src": src, "sig_odd": a, "close_odd": b, "clv": round(a / b - 1, 4)}


OUTCOMES = {"MS": ("1", "X", "2")}


def fair_prob(m, key, t):
    """Pinnacle oranlarından payı ayıklanmış olasılık (iddaa oranı x bu - 1 = beklenen getiri)."""
    mkey, outc = key.split("|", 1)
    outs = OUTCOMES.get(mkey) or (("Alt", "Üst") if mkey.startswith("AU") else None)
    if not outs or outc not in outs:
        return None
    inv = {}
    for o in outs:
        pts = [p for p in (m.get("src", {}).get("pin") or {}).get(f"{mkey}|{o}", []) if p[0] <= t]
        if not pts or not pts[-1][1]:
            return None
        inv[o] = 1 / pts[-1][1]
    return round(inv[outc] / sum(inv.values()), 4)


def pin_ev_close(m, s, fsig, kickoff):
    """Sinyal Pinnacle'da (ilk görüldüğü anki fiyatla) oynansaydı kapanış adil fiyatına göre beklenen getiri."""
    try:
        key = f"{s['market']}|{s['pick']}"
        odd = (fsig.get(key) or {}).get("pin")
        fp = fair_prob(m, key, kickoff)
        return round(odd * fp - 1, 4) if odd and fp else None
    except Exception:
        return None


def market_extra(m, key, until_ts):
    """Limit ve Asya handikabı özetini sinyalle birlikte sakla (karneye geçer)."""
    mkey, outc = key.split("|", 1)
    src = m.get("src", {})
    lim_key = "AH" if mkey == "MS" else mkey
    lim = [p for p in (src.get("lim") or {}).get(lim_key, []) if p[0] <= until_ts]
    out = {"fair_p": fair_prob(m, key, until_ts)}
    if lim:
        out["lim_open"], out["lim_close"] = lim[0][1], lim[-1][1]
    if mkey == "MS" and outc in ("1", "2"):
        best = None
        for k, s in (src.get("ah") or {}).items():
            line, side = k[2:].split("|")
            if side != outc:
                continue
            pts = [p for p in s if p[0] <= until_ts]
            if len(pts) >= 2 and (best is None or abs(float(line)) < abs(float(best[0]))):
                best = (line, round((pts[0][1] - pts[-1][1]) / pts[0][1], 4))
        if best:
            out["ah_line"], out["ah_drop"] = best
    return out


# ---------------- Kalshi (karne ölçümü) ----------------
def kalshi_market(ev, s):
    """Sinyalin Kalshi karşılığı -> (ticker, yön) ; yön=+1 'evet' fiyatı, -1 'hayır'."""
    from util import team_sim
    mk, pick = s["market"], s["pick"]
    if mk == "MS":
        if pick == "X":
            return next(((m["ticker"], 1) for m in ev["markets"] if m["label"] == "Tie"), None)
        teams = [m for m in ev["markets"] if m["label"] != "Tie"]
        if len(teams) != 2 or pick not in ("1", "2"):
            return None
        me, other = (ev["home"], ev["away"]) if pick == "1" else (ev["away"], ev["home"])
        best = max(teams, key=lambda m: team_sim(m["label"], me) - team_sim(m["label"], other))
        return best["ticker"], 1
    if mk.startswith("AU") and pick in ("Alt", "Üst"):
        line = float(mk[2:])
        for m in ev["markets"]:
            if m["strike"] is not None and abs(float(m["strike"]) - line) < 0.01:
                return m["ticker"], (1 if pick == "Üst" else -1)
    return None


def kalshi_at(candles, sign, lock_ts):
    """Kilit anında adil olasılık (seçilen taraf), son 24 saatteki değişim ve hacim."""
    if not candles:
        return {"kal_p": None, "kal_move": None, "kal_vol": None}
    p1 = _price_at([[c[0], c[1]] for c in candles], lock_ts)
    before = [c for c in candles if c[0] <= lock_ts - 24 * 3600]
    p0 = before[-1][1] if before else None
    f = (lambda p: p) if sign == 1 else (lambda p: 1 - p)
    vol = sum(c[2] for c in candles if lock_ts - 24 * 3600 < c[0] <= lock_ts)
    return {"kal_p": round(f(p1), 3) if p1 is not None else None,
            "kal_move": round(f(p1) - f(p0), 3) if (p1 is not None and p0 is not None) else None,
            "kal_vol": round(vol)}
