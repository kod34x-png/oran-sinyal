"""Her çalıştırmada: oranları çek -> geçmişe ekle -> sinyal üret -> başlamış maçları kilitle
-> biten maçları karneye işle -> web/data dosyalarını yaz."""
import sys
import traceback
from datetime import datetime, timezone, timedelta

import time
import config as C
import sources
import signals
import enrich
from markets import settle
from util import now_ts, iso, load_json, save_json, match_pair

HIST = C.STATE_DIR / "history.json"
PENDING = C.STATE_DIR / "pending.json"
CATALOG = C.STATE_DIR / "market_catalog.json"
NEWS = C.STATE_DIR / "news_cache.json"
OPFIX = C.STATE_DIR / "op_fixtures.json"
KARNE = C.WEB_DATA / "karne.json"
SIGNALS = C.WEB_DATA / "signals.json"


def append_point(series_map, key, ts, odd):
    s = series_map.setdefault(key, [])
    if not s or abs(s[-1][1] - odd) > 1e-9:
        s.append([ts, odd])


LEAGUE = {lg["key"]: lg for lg in C.LEAGUES}


def get_news(cache, team, lang, status):
    ent = cache.get(team)
    if ent and now_ts() - ent["ts"] < C.NEWS_CACHE_HOURS * 3600:
        return ent["hits"]
    try:
        time.sleep(0.4)
        hits = sources.team_news(team, lang)
        cache[team] = {"ts": now_ts(), "hits": hits}
        return hits
    except Exception as e:
        status["news"] = f"hata: {str(e)[:120]}"
        return ent["hits"] if ent else []


def main():
    ts = now_ts()
    hist = load_json(HIST, {"matches": {}})
    pending = load_json(PENDING, [])
    catalog = load_json(CATALOG, {})
    news_cache = load_json(NEWS, {})
    karne = load_json(KARNE, {"entries": []})
    status = {"iddaa": "ok", "pinnacle": "anahtar yok" if not C.PINNWIRE_KEY else "ok",
              "polymarket": "ok", "asya": "anahtar yok" if not C.ODDSPAPI_KEY else "maç sonu",
              "news": "ok", "results": "ok"}

    # 1) iddaa
    try:
        id_events = sources.iddaa_events(catalog)
    except Exception as e:
        id_events = []
        status["iddaa"] = f"hata: {str(e)[:160]}"
    from collections import Counter
    print(f"[iddaa] {len(id_events)} maç", dict(Counter(e["league"] for e in id_events)))

    # 2) Pinnacle
    pin_events = []
    if C.PINNWIRE_KEY:
        try:
            pin_events = sources.pinnacle_events() or []
            print(f"[pinnacle] {len(pin_events)} maç", dict(Counter(e["league"] for e in pin_events)))
            if not pin_events:
                status["pinnacle"] = "maç bulunamadı"
        except Exception as e:
            status["pinnacle"] = f"hata: {str(e)[:160]}"

    pin_cands = {}
    for p in pin_events:
        pin_cands.setdefault(p["league"], []).append((p, p["home"], p["away"], p["kickoff"]))

    # 3) geçmişe ekle
    for ev in id_events:
        if ev["kickoff"] <= ts:   # not: "il" alanı canlı oynanabilirlik bayrağı, canlı maç değil
            continue
        mid = str(ev["iddaa_id"])
        m = hist["matches"].setdefault(mid, {
            "home": ev["home"], "away": ev["away"], "kickoff": ev["kickoff"],
            "first_seen": ts, "src": {"iddaa": {}, "pin": {}}})
        m["kickoff"] = ev["kickoff"]
        m["league"] = ev["league"]
        for k, odd in ev["odds"].items():
            append_point(m["src"]["iddaa"], k, ts, odd)
        p = match_pair(ev["home"], ev["away"], ev["kickoff"], pin_cands.get(ev["league"], []))
        if p:
            m["pin_id"] = p["pin_id"]
            for k, odd in p["odds"].items():
                append_point(m["src"]["pin"], k, ts, odd)
            for k, v in (p.get("limits") or {}).items():
                append_point(m["src"].setdefault("lim", {}), k, ts, v)
            for k, v in (p.get("ah") or {}).items():
                append_point(m["src"].setdefault("ah", {}), k, ts, v)

    # 3b) Polymarket hacmi
    pm_n, pm_err = 0, []
    for lg in C.LEAGUES:
        if not lg.get("pm"):
            continue
        try:
            pms = sources.polymarket_matches(lg["pm"])
        except Exception as e:
            pm_err.append(f"{lg['key']}: {str(e)[:60]}")
            continue
        cands = [(x, x["home"], x["away"], x["kickoff"]) for x in pms]
        for m in hist["matches"].values():
            if m.get("league") != lg["key"] or m.get("locked") or m["kickoff"] <= ts:
                continue
            x = match_pair(m["home"], m["away"], m["kickoff"], cands, window_h=3)
            if x:
                enrich.pm_append(m, x, ts)
                pm_n += 1
    if pm_err:
        status["polymarket"] = "hata: " + "; ".join(pm_err)[:160]
    print(f"[polymarket] {pm_n} maç eşleşti", pm_err or "")

    # 4) sinyaller (yaklaşan maçlar) + kilitleme
    upcoming, live_sigs = [], []
    for mid, m in list(hist["matches"].items()):
        news = m.get("news_at_lock") or []
        locks = m.setdefault("locks", {})
        for lm in C.LOCK_MINUTES:
            lt = m["kickoff"] - lm * 60
            if ts >= lt and str(lm) not in locks:
                sg = signals.compute(m, lt, until_ts=lt, news_hits=news)
                for s_ in sg:
                    key = f"{s_['market']}|{s_['pick']}"
                    s_["pm"] = enrich.pm_info(m, key, lt)
                    s_["asia"] = None   # Asya artık maç bittikten sonra (karne) ölçülüyor
                    s_["clv"] = enrich.clv(m, s_)
                    s_["extra"] = enrich.market_extra(m, key, lt)
                    signals.finalize(s_)
                    s_.pop("spark", None)
                sg.sort(key=signals.sort_key)
                locks[str(lm)] = sg
        if ts >= m["kickoff"] - 5 * 60:
            if not m.get("locked"):
                pending.append({"id": mid, "league": m.get("league", "TR1"), "home": m["home"], "away": m["away"],
                                "kickoff": m["kickoff"], "signals": locks.get("5", []),
                                "locks": {k: v for k, v in locks.items() if k != "5"}, "tries": 0})
                m["locked"] = True
            continue
        hours_left = (m["kickoff"] - ts) / 3600
        news = []
        if hours_left <= 48:
            lang = LEAGUE.get(m.get("league", "TR1"), {}).get("lang", "tr")
            news = get_news(news_cache, m["home"], lang, status) + get_news(news_cache, m["away"], lang, status)
            m["news_at_lock"] = news
        sigs = signals.compute(m, ts, news_hits=news)
        enrich.remember_first(m, sigs, ts)
        live_sigs.append((mid, m, sigs))

    for mid, m, sigs in live_sigs:
        for s_ in sigs:
            key = f"{s_['market']}|{s_['pick']}"
            s_["pm"] = enrich.pm_info(m, key, ts)
            s_["asia"] = enrich.asia_info(m, key)
            signals.finalize(s_)
            lh = m.setdefault("lvl_hist", {}).setdefault(key, [])
            if not lh or lh[-1][1] != s_["level"]:
                lh.append([ts, s_["level"]])
            s_["history"] = [[iso(t), l] for t, l in lh[-4:]]
        sigs.sort(key=signals.sort_key)
        # Kalkan sinyaller: bir saat boyunca "kalktı" notuyla gösterilir
        hidden = {f"{x['market']}|{x['pick']}": x for x in sigs if x.get("shadow")}
        cur_keys = {f"{x['market']}|{x['pick']}" for x in sigs if not x.get("shadow")}
        dropped = m.setdefault("dropped", {})
        for key, prev in (m.get("last_shown") or {}).items():
            if key in cur_keys:
                dropped.pop(key, None)
                continue
            if key not in dropped:
                dropped[key] = {"ts": ts, "sig": prev, "reason": signals.hidden_reason(hidden[key]) if key in hidden
                                else signals.drop_reason(m, key, ts, bool(m.get("news_at_lock")))}
        for key in [k for k, d in dropped.items() if ts - d["ts"] > 3600 or k in cur_keys]:
            dropped.pop(key, None)
        m["last_shown"] = {f"{x['market']}|{x['pick']}": {k: x.get(k) for k in ("market", "market_label", "pick", "pick_label", "level", "iddaa", "pin")} for x in sigs if not x.get("shadow")}
        removed = [{**d["sig"], "removed_at": iso(d["ts"]), "reason": d["reason"]} for d in dropped.values()]
        mins_left = (m["kickoff"] - ts) / 60
        lk = m.get("league", "TR1")
        upcoming.append({"id": mid, "league": lk, "league_name": LEAGUE.get(lk, {}).get("name", lk),
                         "home": m["home"], "away": m["away"],
                         "kickoff": m["kickoff"], "kickoff_iso": iso(m["kickoff"]),
                         "tracking_since": iso(m["first_seen"]),
                         "pinnacle": bool(m.get("pin_id")),
                         "pm_volume": round(m.get("pm_total") or 0),
                         "final": mins_left <= C.FINAL_WINDOW_MIN,
                         "signals": [x for x in sigs if not x.get("shadow")],
                         "shadow_count": sum(1 for x in sigs if x.get("shadow")),
                         "removed": [x for x in removed if x.get("level") in C.SHOW_LEVELS and (x.get("iddaa") or {}).get("cur", 0) < C.MAX_ODD]})

    # 5) sonuçlar -> karne (lig lig); Asya geçmişi maç bitince (ücretsiz plan yalnız bitmiş maç veriyor)
    opq = enrich.quota_load() if C.ODDSPAPI_KEY else None
    opfix = load_json(OPFIX, {}) if C.ODDSPAPI_KEY else {}
    due = [p for p in pending if ts > p["kickoff"] + int(2.5 * 3600)]
    settled_ids, failed = set(), []
    kx_cache = {}
    status["kalshi"] = "ok"
    for lk in sorted({p.get("league", "TR1") for p in due}):
        group = [p for p in due if p.get("league", "TR1") == lk]
        d0 = datetime.fromtimestamp(min(p["kickoff"] for p in group), tz=timezone.utc) - timedelta(days=1)
        d1 = datetime.fromtimestamp(max(p["kickoff"] for p in group), tz=timezone.utc) + timedelta(days=1)
        res = []
        try:
            res += sources.espn_results(LEAGUE[lk]["espn"], d0.strftime("%Y%m%d"), d1.strftime("%Y%m%d"))
        except Exception as e:
            failed.append(f"{lk} ESPN: {str(e)[:60]}")
        if C.FOOTBALL_DATA_KEY and LEAGUE[lk].get("fd"):
            try:
                res += sources.football_data_results(LEAGUE[lk]["fd"], d0.strftime("%Y-%m-%d"), d1.strftime("%Y-%m-%d"))
            except Exception as e:
                failed.append(f"{lk} FD: {str(e)[:60]}")
        if LEAGUE[lk].get("tsdb"):
            try:
                res += sources.tsdb_results(LEAGUE[lk]["tsdb"])
            except Exception as e:
                failed.append(f"{lk} TSDB: {str(e)[:60]}")
        res = [r for r in res if r["done"] and r["ft"]]
        cands = [(r, r["home"], r["away"], r["kickoff"]) for r in res]
        for p in group:
            r = match_pair(p["home"], p["away"], p["kickoff"], cands, window_h=30)
            if not (r and r["done"] and r["ft"]):
                continue
            variants = [("5", p["signals"])] + sorted((p.get("locks") or {}).items())
            asia_hist = asia_after(p, variants, opq, opfix, ts, status)
            fsig = (hist["matches"].get(p["id"]) or {}).get("first_sig") or {}
            kal = kalshi_after(p, lk, variants, kx_cache, status)
            for lock_key, sigs_ in variants:
                for s_ in sigs_:
                    ok = settle(s_["market"], s_["pick"], r["ft"], r["ht"])
                    unknown = s_["market"] == "IY" and r["ht"] is None
                    ex = s_.get("extra") or {}
                    karne["entries"].append({
                        "id": p["id"], "league": lk, "home": p["home"], "away": p["away"],
                        "kickoff": iso(p["kickoff"]), "score": f"{r['ft'][0]}-{r['ft'][1]}",
                        "ht": f"{r['ht'][0]}-{r['ht'][1]}" if r["ht"] else None,
                        "lock": int(lock_key),
                        "market": s_["market"], "pick_label": s_["pick_label"],
                        "level": s_["level"], "raw_level": s_.get("raw_level", s_["level"]), "confirmed": s_.get("confirmed"),
                        "shadow": s_.get("shadow", False), "longshot": s_.get("longshot", False),
                        "odd": s_["iddaa"]["cur"], "pin_odd": (s_["pin"] or {}).get("cur"),
                        "news": bool(s_.get("news")), "late": s_.get("late", False),
                        "pm": (s_.get("pm") or {}).get("confirm"),
                        **enrich.asia_at(asia_hist, s_, (fsig.get(f"{s_['market']}|{s_['pick']}") or {}).get("ts"),
                                         p["kickoff"] - int(lock_key) * 60),
                        "clv": (s_.get("clv") or {}).get("clv"), "clv_src": (s_.get("clv") or {}).get("src"),
                        **kal(s_, p["kickoff"] - int(lock_key) * 60),
                        "lim_open": ex.get("lim_open"), "lim_close": ex.get("lim_close"),
                        "ah_line": ex.get("ah_line"), "ah_drop": ex.get("ah_drop"),
                        "fair_p": ex.get("fair_p"),
                        # 1 Oca 2027 (ölçüm, kural değil): ilk sinyal anındaki Pinnacle oranı x kapanıştaki adil olasılık - 1
                        "pin_ev_close": enrich.pin_ev_close(hist["matches"].get(p["id"]) or {}, s_, fsig, p["kickoff"]),
                        "result": "bilinmiyor" if unknown else ("iade" if ok is None else ("tuttu" if ok else "tutmadı")),
                    })
            settled_ids.add(p["id"])
    if failed:
        status["results"] = "hata: " + "; ".join(failed)[:200]
    if opq is not None:
        enrich.quota_save(opq)
        save_json(OPFIX, opfix)
        status["asya_kota"] = f"{opq['used']}/{C.ODDSPAPI_MONTHLY_CAP}"
    keep = []
    for p in pending:
        if p["id"] in settled_ids:
            hist["matches"].pop(p["id"], None)
            continue
        if p in due:
            p["tries"] += 1
            if p["tries"] >= 72:                 # ~3 gün denendi, bırak
                hist["matches"].pop(p["id"], None)
                continue
        keep.append(p)
    pending = keep

    # 6) yaz
    upcoming.sort(key=lambda x: x["kickoff"])
    with_sig = [u for u in upcoming if u["signals"] or u.get("removed")]
    save_json(SIGNALS, {
        "updated": iso(ts), "status": status,
        "tracked_matches": len(upcoming), "matches": with_sig,
        "leagues": [{"key": lg["key"], "name": lg["name"]} for lg in C.LEAGUES],
        "quiet_matches": [{"league": u["league"], "home": u["home"], "away": u["away"], "kickoff_iso": u["kickoff_iso"]}
                          for u in upcoming if not u["signals"] and not u.get("removed")],
    })
    karne["updated"] = iso(ts)
    save_json(KARNE, karne)
    save_json(HIST, hist)
    save_json(PENDING, pending)
    save_json(CATALOG, catalog, pretty=True)
    save_json(NEWS, news_cache)
    print("[durum]", status)
    print(f"[sinyal] {len(with_sig)} maçta sinyal, {len(upcoming)} maç takipte, {len(pending)} sonuç bekliyor")
    return 0 if status["iddaa"] == "ok" else 1



def asia_after(p, variants, q, opfix, ts, status):
    """Bitmiş maç için OddsPapi geçmişi (1 sorgu). Yalnız Maç Sonucu sinyali varsa."""
    if q is None or not any(s_["market"] == "MS" for _, sg in variants for s_ in sg):
        return None
    lg = LEAGUE.get(p.get("league"))
    if not lg or not lg.get("op") or not enrich.quota_ok(q, hist=True):
        return None
    try:
        ent = opfix.get(p["league"])
        fc = [(f, f["home"], f["away"], f["kickoff"]) for f in (ent or {}).get("list", [])]
        f = match_pair(p["home"], p["away"], p["kickoff"], fc, window_h=3) if fc else None
        if not f and (not ent or ts - ent["ts"] > 12 * 3600):
            if not enrich.quota_ok(q):
                return None
            enrich.quota_use(q)
            opfix[p["league"]] = ent = {"ts": ts, "list": sources.oddspapi_fixtures(lg["op"])}
            fc = [(f, f["home"], f["away"], f["kickoff"]) for f in ent["list"]]
            f = match_pair(p["home"], p["away"], p["kickoff"], fc, window_h=3)
        if not f:
            return None
        enrich.quota_use(q, hist=True)
        return sources.oddspapi_history(f["fid"])
    except Exception as e:
        status["asya"] = f"hata: {str(e)[:120]}"
        return None

def kalshi_after(p, lk, variants, cache, status):
    """Bitmiş maç için Kalshi fiyat geçmişi; dönen fonksiyon (sinyal, kilit_ts) -> karne alanları."""
    empty = lambda s_, t: {"kal_p": None, "kal_move": None, "kal_vol": None}
    kx = (LEAGUE.get(lk) or {}).get("kx")
    if not kx:
        return empty
    try:
        cand = {}
        for _, sg in variants:
            for s_ in sg:
                ser = f"KX{kx}" + ("GAME" if s_["market"] == "MS" else "TOTAL")
                if s_["market"] == "MS" or s_["market"].startswith("AU"):
                    cand.setdefault(ser, []).append(s_)
        found = {}
        for ser, sigs_ in cand.items():
            if ser not in cache:
                cache[ser] = sources.kalshi_events(ser, p["kickoff"] - 5 * 86400)
            ev = match_pair(p["home"], p["away"], p["kickoff"],
                            [(e, e["home"], e["away"], e["kickoff"]) for e in cache[ser]], window_h=4)
            if not ev:
                continue
            for s_ in sigs_:
                key = f"{s_['market']}|{s_['pick']}"
                if key in found:
                    continue
                mt = enrich.kalshi_market(ev, s_)
                if mt:
                    found[key] = (sources.kalshi_candles(ser, mt[0], p["kickoff"] - 72 * 3600, p["kickoff"]), mt[1])

        def f(s_, lock_ts):
            c = found.get(f"{s_['market']}|{s_['pick']}")
            return enrich.kalshi_at(c[0], c[1], lock_ts) if c else empty(s_, lock_ts)
        return f
    except Exception as e:
        status["kalshi"] = f"hata: {str(e)[:120]}"
        return empty


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
