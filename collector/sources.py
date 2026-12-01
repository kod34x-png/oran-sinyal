"""Veri kaynakları: iddaa.com, Pinnacle (PinnWire), ESPN skorlar, Google Haberler."""
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import config as C
from util import http_json, http_get, parse_iso, now_ts
from markets import family_of, canon_outcome, market_key


# ---------------- iddaa ----------------
def iddaa_market_config():
    try:
        data = http_json(f"{C.IDDAA_BASE}/get_market_config")["data"]["m"]
    except Exception as e:
        print(f"[iddaa] market config alınamadı: {e}")
        return {}
    out = {}
    for k, v in data.items():
        if isinstance(v, dict):
            out[str(k)] = v.get("n") or ""
    return out


def iddaa_league_map():
    """iddaa yarışma id -> lig key. Adla çözülür, bulunamazsa yedek ci."""
    by_name = {}
    try:
        comps = http_json(f"{C.IDDAA_BASE}/competitions").get("data", [])
        for c in comps:
            if str(c.get("si")) == "1":
                by_name[(c.get("n") or "").strip()] = c.get("i")
    except Exception as e:
        print(f"[iddaa] yarışma listesi alınamadı: {e}")
    out = {}
    for lg in C.LEAGUES:
        ci = by_name.get(lg["iddaa"], lg["ci"])
        if ci is None:
            print(f"[iddaa] UYARI: '{lg['iddaa']}' bulunamadı")
            continue
        out[int(ci)] = lg["key"]
    return out


def iddaa_events(catalog):
    """Takip edilen liglerin maçları + pazar oranları.
    catalog: state'teki pazar kataloğu (yerinde güncellenir)."""
    names = iddaa_market_config()
    leagues = iddaa_league_map()
    raw = http_json(f"{C.IDDAA_BASE}/events", {"st": 1, "type": 0, "version": 0})
    events = raw.get("data", {}).get("events", [])
    out = []
    for ev in events:
        try:
            lkey = leagues.get(int(ev.get("ci")))
        except (TypeError, ValueError):
            lkey = None
        if not lkey:
            continue
        odds = {}
        for m in ev.get("m", []) or []:
            t, st, sov = m.get("t"), m.get("st"), m.get("sov")
            outs = m.get("o") or []
            oname = [o.get("n", "") for o in outs]
            cfg_name = names.get(f"{t}_{st}", "")
            ck = f"{t}_{st}"
            if ck not in catalog:
                catalog[ck] = {"name": cfg_name, "outcomes": oname, "sov": sov}
            fam = family_of(t, st, sov, cfg_name, oname)
            if not fam:
                continue
            if fam[0] == "IY":
                continue                         # 29 Kas: İY skoru gelmediği için kaldırıldı
            mk = market_key(*fam)
            if fam[0] == "AU" and not (0.5 <= fam[1] <= 4.5):
                continue
            for o in outs:
                odd = o.get("odd")
                if not odd or odd <= 1.0:
                    continue
                odds[f"{mk}|{canon_outcome(fam[0], o.get('n', ''))}"] = round(float(odd), 2)
        out.append({
            "league": lkey,
            "iddaa_id": ev.get("i"),
            "home": ev.get("hn"),
            "away": ev.get("an"),
            "kickoff": int(ev.get("d") or 0),
            "live": bool(ev.get("il")),
            "odds": odds,
        })
    return out


# ---------------- Pinnacle ----------------
def pinnacle_events():
    if not C.PINNWIRE_KEY:
        return None
    raw = http_json(f"{C.PINNWIRE_BASE}/kit/v1/prematch/fixtures", {"sport_id": 1},
                    headers={"x-api-key": C.PINNWIRE_KEY})
    items = raw if isinstance(raw, list) else (raw.get("events") or raw.get("data") or raw.get("fixtures") or [])
    if isinstance(items, dict):
        items = items.get("events") or items.get("fixtures") or list(items.values())
    leagues = sorted({str(e.get("league_name")) for e in items if isinstance(e, dict)})
    print(f"[pinnacle] yanıt: {type(raw).__name__} anahtarlar={list(raw)[:8] if isinstance(raw, dict) else '-'} "
          f"etkinlik={len(items)} lig={len(leagues)}")
    want = {lg["pin"].lower(): lg["key"] for lg in C.LEAGUES}
    missing = [n for n in want if n not in {l.lower() for l in leagues}]
    if missing:
        print("[pinnacle] UYARI: bulunamayan ligler:", missing,
              "| benzerleri:", [l for l in leagues if any(w.split(" - ")[0] in l.lower() for w in missing)][:15])
    out = []
    for ev in items:
        lkey = want.get((ev.get("league_name") or "").lower())
        if not lkey:
            continue
        p0 = (ev.get("periods") or {}).get("num_0") or {}
        odds = {}
        ml = p0.get("money_line") or {}
        for side, oc in (("home", "1"), ("draw", "X"), ("away", "2")):
            if ml.get(side):
                odds[f"MS|{oc}"] = round(float(ml[side]), 3)
        for pts, tot in (p0.get("totals") or {}).items():
            try:
                line = float(tot.get("points", pts))
            except (TypeError, ValueError):
                continue
            if line not in (1.5, 2.5, 3.5):
                continue
            if tot.get("over"):
                odds[f"AU{line:g}|Üst"] = round(float(tot["over"]), 3)
            if tot.get("under"):
                odds[f"AU{line:g}|Alt"] = round(float(tot["under"]), 3)
        # Sadece kayıt (kurala girmez): bahis limitleri ve Asya handikabı
        limits, ah = {}, {}
        if isinstance(ml, dict) and ml.get("max"):
            limits["MS"] = _num(ml.get("max"))
        for pts, tot in (p0.get("totals") or {}).items():
            if isinstance(tot, dict) and tot.get("max"):
                try:
                    limits[f"AU{float(tot.get('points', pts)):g}"] = _num(tot["max"])
                except (TypeError, ValueError):
                    pass
        for pts, sp in (p0.get("spreads") or {}).items():
            if not isinstance(sp, dict):
                continue
            try:
                hdp = float(sp.get("hdp", sp.get("points", pts)))
            except (TypeError, ValueError):
                continue
            if abs(hdp) > 2.5:
                continue
            if sp.get("home"):
                ah[f"AH{hdp:+g}|1"] = round(float(sp["home"]), 3)
            if sp.get("away"):
                ah[f"AH{hdp:+g}|2"] = round(float(sp["away"]), 3)
            if sp.get("max"):
                limits["AH"] = max(limits.get("AH", 0), _num(sp["max"]))
        if not _SHAPE_LOGGED and p0:
            _SHAPE_LOGGED.append(1)
            print("[pinnacle] pazar yapısı:", {k: (list(v.items())[:1] if isinstance(v, dict) else v) for k, v in p0.items()})
        try:
            k = parse_iso(ev["starts"])
        except Exception:
            continue
        out.append({"league": lkey, "pin_id": ev.get("event_id"), "home": ev.get("home"),
                    "away": ev.get("away"), "kickoff": k, "odds": odds,
                    "limits": {k_: v for k_, v in limits.items() if v}, "ah": ah})
    return out


_SHAPE_LOGGED = []


def _num(x):
    try:
        return round(float(x), 2)
    except (TypeError, ValueError):
        return 0


# ---------------- ESPN skorlar ----------------
def espn_results(code, date_from, date_to):
    """date_* = 'YYYYMMDD'. ESPN artık tarih aralığını reddediyor (HTTP 400): gün gün sorgulanır.
    -> [{home, away, kickoff, ft:(h,a), ht:(h,a)|None, done}]"""
    from datetime import datetime as _dt, timedelta as _td
    d, end = _dt.strptime(date_from, "%Y%m%d"), _dt.strptime(date_to, "%Y%m%d")
    out, errors = [], []
    while d <= end:
        try:
            raw = http_json(C.ESPN_SCOREBOARD.format(code=code), {"dates": d.strftime("%Y%m%d")})
            out += _espn_parse(raw)
        except Exception as e:
            errors.append(f"{d:%m%d}: {str(e)[-60:]}")
        d += _td(days=1)
    if errors and not out:
        raise RuntimeError("; ".join(errors)[:200])
    return out


def _espn_parse(raw):
    out = []
    for ev in raw.get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        st = (comp.get("status") or {}).get("type") or {}
        teams = {c.get("homeAway"): c for c in comp.get("competitors", [])}
        if "home" not in teams or "away" not in teams:
            continue
        h, a = teams["home"], teams["away"]

        def score(c):
            try:
                return int(float(c.get("score")))
            except (TypeError, ValueError):
                return None

        ft = (score(h), score(a))
        ht = None
        try:
            lh, la = h.get("linescores") or [], a.get("linescores") or []
            if lh and la:
                ht = (int(float(lh[0]["value"])), int(float(la[0]["value"])))
        except Exception:
            ht = None
        out.append({
            "home": h["team"].get("displayName"), "away": a["team"].get("displayName"),
            "kickoff": parse_iso(ev["date"]),
            "ft": ft if None not in ft else None, "ht": ht,
            "done": bool(st.get("completed")),
            "status": st.get("name"),
        })
    return out


def tsdb_results(league_id):
    """TheSportsDB (1. Lig için): son haftanın ve bir önceki haftanın sonuçları. İY skoru yok."""
    past = http_json(f"{C.TSDB_BASE}/eventspastleague.php", {"id": league_id}).get("events") or []
    rounds, season = set(), None
    for e in past:
        try:
            r = int(e.get("intRound"))
            rounds |= {r, r - 1}
            season = e.get("strSeason") or season
        except (TypeError, ValueError):
            pass
    events = list(past)
    for r in sorted(rounds):
        if r < 1 or not season:
            continue
        events += http_json(f"{C.TSDB_BASE}/eventsround.php", {"id": league_id, "r": r, "s": season}).get("events") or []
    out, seen = [], set()
    for e in events:
        key = e.get("idEvent")
        if key in seen:
            continue
        seen.add(key)
        try:
            ts_ = e.get("strTimestamp") or f"{e['dateEvent']}T{e.get('strTime') or '00:00:00'}"
            k = parse_iso(ts_[:19] + "Z")
        except Exception:
            continue
        hs, as_ = e.get("intHomeScore"), e.get("intAwayScore")
        done = (e.get("strStatus") or "").upper() in ("FT", "AET", "PEN", "MATCH FINISHED") and hs not in (None, "") and as_ not in (None, "")
        out.append({"home": e.get("strHomeTeam"), "away": e.get("strAwayTeam"), "kickoff": k,
                    "ft": (int(hs), int(as_)) if done else None, "ht": None, "done": done,
                    "status": e.get("strStatus")})
    return out


# ---------------- Haberler ----------------
def team_news(team, lang="tr"):
    """Takımla ilgili son NEWS_WINDOW_HOURS içindeki kritik haber başlıkları."""
    kw = " OR ".join(f'"{k}"' for k in C.NEWS_QUERY[lang])
    q = f'"{team}" ({kw}) when:2d'
    txt = http_get(C.NEWS_RSS, {"q": q, **C.NEWS_LOCALE[lang]},
                   headers={"Accept": "application/rss+xml, application/xml"}, retries=1)
    root = ET.fromstring(txt)
    cutoff = now_ts() - C.NEWS_WINDOW_HOURS * 3600
    words = [w for w in re.sub(r"[^\w ]", " ", team.lower()).split() if len(w) >= 4 and w not in ("united", "city", "club", "spor")]
    tname = max(words, key=len) if words else team.lower()
    hits = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        tl = title.lower()
        try:
            ts = int(parsedate_to_datetime(it.findtext("pubDate")).timestamp())
        except Exception:
            continue
        if ts < cutoff or tname not in tl:
            continue
        if any(k in tl for k in C.NEWS_KEYWORDS):
            hits.append({"title": re.sub(r"\s+", " ", title)[:160],
                         "link": it.findtext("link"), "ts": ts})
    return hits[:5]


# ---------------- Polymarket (maç başı gerçek para hacmi) ----------------
def polymarket_matches(series_id):
    """-> [{home, away, kickoff, prices:{1,X,2}, volumes:{1,X,2}, total_volume}]"""
    import json as _json
    from datetime import datetime as _dt, timezone as _tz
    from util import team_sim
    now = now_ts()
    # Yanıt yan piyasalarla birlikte çok büyüyor (4 MB+); küçük sayfalarla çek.
    raw, offset, page = [], 0, 40
    since = _dt.now(_tz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for _ in range(10):
        chunk = http_json(f"{C.POLYMARKET_BASE}/events",
                          {"series_id": series_id, "closed": "false", "limit": page,
                           "offset": offset, "end_date_min": since})
        if not isinstance(chunk, list) or not chunk:
            break
        raw += chunk
        if len(chunk) < page:
            break
        offset += page
    out = []
    for ev in raw:
        title = ev.get("title") or ""
        if " - " in title or " vs. " not in title:
            continue                                  # yan piyasalar (korner, skor vb.)
        try:
            k = parse_iso((ev.get("startTime") or ev.get("endDate")).replace(" ", "T"))
        except Exception:
            continue
        if not (now - 3600 < k < now + 8 * 86400):
            continue
        home, away = [x.strip() for x in title.split(" vs. ", 1)]
        prices, vols = {}, {}
        for mk in ev.get("markets") or []:
            if mk.get("sportsMarketType") != "moneyline":
                continue
            git = mk.get("groupItemTitle") or ""
            if git.lower().startswith("draw"):
                oc = "X"
            elif team_sim(git, home) >= team_sim(git, away):
                oc = "1"
            else:
                oc = "2"
            try:
                p = float(_json.loads(mk.get("outcomePrices") or "[]")[0])
            except Exception:
                continue
            prices[oc] = round(p, 4)
            vols[oc] = round(float(mk.get("volumeNum") or 0), 2)
        if len(prices) == 3:
            out.append({"home": home, "away": away, "kickoff": k, "prices": prices,
                        "volumes": vols, "total_volume": round(sum(vols.values()), 2)})
    return out


# ---------------- OddsPapi (Asya keskin şirketleri + gerçek açılış) ----------------
def oddspapi_fixtures(tournament_id):
    from datetime import datetime as _dt, timezone as _tz
    raw = http_json(f"{C.ODDSPAPI_BASE}/fixtures", {"tournamentId": tournament_id, "apiKey": C.ODDSPAPI_KEY})
    now = now_ts()
    out = []
    for f in raw if isinstance(raw, list) else []:
        try:
            k = parse_iso(f["startTime"].replace(".000Z", "Z"))
        except Exception:
            continue
        if now - 4 * 86400 < k < now + 10 * 86400:
            out.append({"fid": f["fixtureId"], "home": f.get("participant1Name"),
                        "away": f.get("participant2Name"), "kickoff": k})
    return out


OP_OUTCOME = {"101": "1", "102": "X", "103": "2"}


def oddspapi_history(fixture_id):
    """-> {bookmaker: {"1": [[ts, price],...], "X": ..., "2": ...}} (1X2 pazarı)"""
    from util import parse_iso as _p
    raw = http_json(f"{C.ODDSPAPI_BASE}/historical-odds",
                    {"fixtureId": fixture_id, "bookmakers": "pinnacle," + ",".join(C.ASIA_BOOKS),
                     "apiKey": C.ODDSPAPI_KEY})
    out = {}
    for bk, v in (raw.get("bookmakers") or {}).items():
        m = (v.get("markets") or {}).get("101") or {}
        series = {}
        for oid, ov in (m.get("outcomes") or {}).items():
            oc = OP_OUTCOME.get(str(oid))
            pts = ((ov.get("players") or {}).get("0")) or []
            s = []
            for pnt in pts:
                if not pnt.get("active", True) or not pnt.get("price"):
                    continue
                try:
                    t_ = pnt.get("changedAt") or pnt.get("createdAt")
                    if isinstance(t_, (int, float)):
                        t_ = int(t_ / 1000) if t_ > 1e11 else int(t_)
                    else:
                        t_ = _p(str(t_).replace(".000Z", "Z")[:19] + "Z")
                    s.append([t_, float(pnt["price"])])
                except Exception:
                    continue
            if oc and s:
                s.sort()
                series[oc] = s
        if series:
            out[bk] = series
    return out


# ---------------- Kalshi (bitmiş maç fiyat geçmişi, anahtarsız) ----------------
KX_ALIAS = {"PSG": "Paris Saint Germain", "Stade Rennais": "Rennes", "Man City": "Manchester City",
            "Man United": "Manchester United", "Atletico": "Atletico Madrid", "Inter": "Inter"}


def kalshi_events(series, since_ts):
    """-> [{"home","away","kickoff","markets":[{"ticker","label","strike"}]}] (sonuçlanmış maçlar)"""
    out, cur = [], ""
    for _ in range(5):
        prm = {"series_ticker": series, "status": "settled", "limit": 200,
               "with_nested_markets": "true", "min_close_ts": since_ts}
        if cur:
            prm["cursor"] = cur
        raw = http_json(f"{C.KALSHI_BASE}/events", prm)
        for ev in raw.get("events") or []:
            t = [KX_ALIAS.get(x.strip(), x.strip()) for x in (ev.get("title") or "").split(":")[0].split(" vs ")]
            ms = ev.get("markets") or []
            if len(t) != 2 or not ms or not ms[0].get("occurrence_datetime"):
                continue
            try:
                k = parse_iso(ms[0]["occurrence_datetime"]) - C.KALSHI_OCC_OFFSET_H * 3600
            except Exception:
                continue
            out.append({"home": t[0].strip(), "away": t[1].strip(), "kickoff": k,
                        "markets": [{"ticker": m["ticker"], "label": m.get("yes_sub_title") or "",
                                     "strike": m.get("floor_strike")} for m in ms]})
        cur = raw.get("cursor")
        if not cur or not raw.get("events"):
            break
    return out


def kalshi_candles(series, ticker, start_ts, end_ts):
    """-> [[ts, olasılık, hacim], ...] saatlik (son işlem, yoksa alış/satış ortası)"""
    raw = http_json(f"{C.KALSHI_BASE}/series/{series}/markets/{ticker}/candlesticks",
                    {"start_ts": start_ts, "end_ts": end_ts, "period_interval": 60})
    out = []
    for c in raw.get("candlesticks") or []:
        p = (c.get("price") or {}).get("close_dollars")
        if not p:
            b, a = (c.get("yes_bid") or {}).get("close_dollars"), (c.get("yes_ask") or {}).get("close_dollars")
            p = (float(b) + float(a)) / 2 if b and a else None
        if p:
            out.append([int(c["end_period_ts"]), float(p), float(c.get("volume_fp") or 0)])
    return out


# ---------------- football-data.org (yedek skor) ----------------
def football_data_results(code, date_from, date_to):
    """date_* = 'YYYY-MM-DD'"""
    raw = http_json(f"{C.FOOTBALL_DATA_BASE}/competitions/{code}/matches",
                    {"dateFrom": date_from, "dateTo": date_to},
                    headers={"X-Auth-Token": C.FOOTBALL_DATA_KEY})
    out = []
    for m in raw.get("matches", []):
        ft = (m.get("score") or {}).get("fullTime") or {}
        ht = (m.get("score") or {}).get("halfTime") or {}
        done = m.get("status") == "FINISHED" and ft.get("home") is not None
        out.append({"home": m["homeTeam"].get("name"), "away": m["awayTeam"].get("name"),
                    "kickoff": parse_iso(m["utcDate"]),
                    "ft": (ft["home"], ft["away"]) if done else None,
                    "ht": (ht["home"], ht["away"]) if done and ht.get("home") is not None else None,
                    "done": done, "status": m.get("status")})
    return out
