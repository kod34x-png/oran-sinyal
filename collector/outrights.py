"""Uzun vadeli (şampiyonluk) pazarları gölge ölçümü (1 Ocak 2027 — kurala/siteye girmez).

iddaa'nın uzun vadeli oranlarını (events type=2) Polymarket'in likit şampiyonluk pazarlarıyla
karşılaştırır. 1 Ocak deneyi: maç pazarlarında hiç görülmeyen artı getirili fiyat burada
3/34 kayıtta çıktı (ör. Leverkusen 5.40 vs Polymarket %21). Polymarket'in doğru olup olmadığı
henüz bilinmiyor; bu dosya iki fiyatın zamanla kime doğru yaklaştığını ölçmek için kayıt tutar.
state/outrights.json'a 12 saatte bir anlık görüntü yazar. Hata olursa sessizce çıkar."""
import sys

import config as C
from util import http_json, now_ts, load_json, save_json, team_sim

OUT = C.STATE_DIR / "outrights.json"
EVERY_SEC = 12 * 3600
KEEP_DAYS = 120
MAX_SPREAD = 0.03      # Polymarket alış-satış farkı bundan genişse fiyat güvenilmez sayılır
MIN_MID = 0.02

# iddaa başlığının başı -> Polymarket etkinlik slug'ı
PAIRS = {
    "İngiltere Premier Lig - Şampiyon Kim Olur": "epl-2027-champion-20260701200428749",
    "İspanya La Liga - Şampiyon Kim Olur": "laliga-2027-champion-20260701200737375",
    "İtalya Serie A - Şampiyon Kim Olur": "serie-a-2027-champion-20260701200118390",
    "Almanya Bundesliga - Şampiyon Kim Olur": "bundesliga-2027-champion-20260708164840303",
    "Fransa Ligue 1 - Şampiyon Kim Olur": "ligue-1-2027-champion-20260701201053335",
    "Türkiye Süper Lig - Şampiyon Kim Olur": "2027-soccer-sper-lig-winner",
    "UEFA Şampiyonlar Ligi - Şampiyon Kim Olur": "uefa-champions-league-2027-champion-20260701202025549",
    "UEFA Avrupa Ligi - Şampiyon Kim Olur": "uefa-europa-league-2027-champion-20260701202403681",
}


def iddaa_outrights():
    raw = http_json(f"{C.IDDAA_BASE}/events", {"st": 1, "type": 2, "version": 0})
    out = {}
    for ev in raw.get("data", {}).get("events", []) or []:
        title = ev.get("n") or ""
        for key in PAIRS:
            if title.startswith(key):
                for m in ev.get("m") or []:
                    out[key] = {o.get("n"): float(o["odd"]) for o in m.get("o") or []
                                if o.get("odd") and o["odd"] > 1.0}
                    break
    return out


def polymarket_event(slug):
    raw = http_json(f"{C.POLYMARKET_BASE}/events", {"slug": slug})
    ev = raw[0] if isinstance(raw, list) and raw else {}
    prices = {}
    for m in ev.get("markets") or []:
        if m.get("closed"):
            continue
        try:
            bid, ask = float(m.get("bestBid") or 0), float(m.get("bestAsk") or 0)
        except (TypeError, ValueError):
            continue
        name = m.get("groupItemTitle") or m.get("question") or ""
        if ask > 0 and name:
            prices[name] = (bid, ask)
    return prices


def compare(idd, pm):
    """-> [[ad, iddaa_oran, pm_alış, pm_satış, beklenen_getiri(orta)]] yalnız güvenilir fiyatlar"""
    rows = []
    for name, odd in idd.items():
        best = max(pm, key=lambda k: team_sim(name, k), default=None)
        if not best or team_sim(name, best) < 0.7:
            continue
        bid, ask = pm[best]
        mid = (bid + ask) / 2
        if ask - bid > MAX_SPREAD or mid < MIN_MID:
            continue
        rows.append([name, odd, round(bid, 4), round(ask, 4), round(odd * mid - 1, 4)])
    return rows


def run(ts=None, fetch_iddaa=iddaa_outrights, fetch_pm=polymarket_event):
    ts = ts or now_ts()
    data = load_json(OUT, {"snaps": []})
    if data["snaps"] and ts - data["snaps"][-1]["ts"] < EVERY_SEC:
        return 0
    idd = fetch_iddaa()
    snap = {"ts": ts, "m": {}}
    for key, slug in PAIRS.items():
        if key not in idd:
            continue
        try:
            rows = compare(idd[key], fetch_pm(slug))
        except Exception as e:
            print(f"[outrights] {key}: {str(e)[:100]}")
            continue
        if rows:
            snap["m"][key] = rows
    data["snaps"] = [s for s in data["snaps"] if ts - s["ts"] < KEEP_DAYS * 86400] + [snap]
    save_json(OUT, data)
    pos = sum(1 for rs in snap["m"].values() for r in rs if r[4] > 0)
    print(f"[outrights] {sum(len(r) for r in snap['m'].values())} fiyat, artı getirili {pos}")
    return pos


if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        print("[outrights] atlandı:", str(e)[:200])
    sys.exit(0)
