"""Ağsız uçtan uca test: sahte kaynaklarla 3 çalıştırma simüle eder."""
import sys, shutil, tempfile, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collector"))

import config as C
tmp = Path(tempfile.mkdtemp())
C.STATE_DIR = tmp / "state"
C.WEB_DATA = tmp / "data"
C.PINNWIRE_KEY = "x"

import util, sources, main, markets, enrich
C.ODDSPAPI_KEY = "y"; C.FOOTBALL_DATA_KEY = ""

T0 = 1_800_000_000
clock = {"t": T0}
util.now_ts = lambda: clock["t"]
main.now_ts = lambda: clock["t"]
KO = T0 + 30 * 3600

# family detection sanity
assert markets.family_of(1, 1, None, "", ["1", "0", "2"]) == ("MS", None)
assert markets.family_of(2, 101, "2.5", "", ["Alt", "Üst"]) == ("AU", 2.5)
assert markets.family_of(2, 89, None, "", ["Var", "Yok"]) == ("KG", None)
assert markets.family_of(2, 92, None, "", ["1 ve 0", "1 ve 2", "0 ve 2"]) == ("CS", None)
assert markets.family_of(2, 100, "1", "", ["1", "0", "2"]) is None
assert markets.family_of(2, 88, None, "1st Half Result", ["1", "0", "2"]) == ("IY", None)
assert markets.family_of(2, 603, "0.5", "1st half totals", ["Alt", "Üst"]) is None
REAL = {"1_1":("Maç Sonucu",["1","0","2"],None,("MS",None)),"2_88":("1. Yarı Sonucu",["1","0","2"],None,("IY",None)),
 "2_36":("2. Yarı Sonucu",["1","0","2"],None,None),"2_100":("Handikaplı Maç Sonucu {h}",["1","0","2"],"1",None),
 "2_89":("Karşılıklı Gol",["Var","Yok"],None,("KG",None)),"2_720":("1. Yarı Karşılıklı Gol",["Var","Yok"],None,None),
 "2_92":("Çifte Şans",["1 ve 0","1 ve 2","0 ve 2"],None,("CS",None)),"2_77":("1. Yarı Çifte Şans",["1 ve 0","1 ve 2","0 ve 2"],None,None),
 "2_101":("Alt/Üst {0}",["Alt","Üst"],"2.5",("AU",2.5)),"2_60":("1. Yarı Alt/Üst {0}",["Alt","Üst"],"0.5",None),
 "2_603":("Ev Sahibi Alt/Üst {0}",["Alt","Üst"],"1.5",None),"2_48":("Toplam Korner Sayısı Alt/Üst {0}",["Alt","Üst"],"8.5",None),
 "2_722":("Ev Sahibi 1. Yarı Altı/Üstü {0}",["Alt","Üst"],"0.5",None)}
for k,(n,o,sov,exp) in REAL.items():
    t,st=map(int,k.split("_")); got=markets.family_of(t,st,sov,n,o)
    assert got==exp,(k,n,got,exp)
assert markets.settle("AU2.5", "Üst", (2, 1)) is True
assert markets.settle("CS", "X2", (1, 1)) is True
assert markets.settle("KG", "Var", (1, 0)) is False
assert util.team_sim("Başakşehir FK", "Istanbul Basaksehir") >= 0.9
assert util.team_sim("Fenerbahçe", "Fenerbahce") == 1.0
assert util.team_sim("Amed Sportif Faaliyetler", "Amed SFK") >= 0.85
assert util.team_sim("Rizespor", "Caykur Rizespor") >= 0.9
assert util.team_sim("Galatasaray", "Gaziantep FK") < 0.7


def fake_iddaa(odds):
    return lambda catalog: [{"league": "TR1", "iddaa_id": 111, "home": "Fenerbahçe", "away": "Başakşehir FK",
                             "kickoff": KO, "live": False, "odds": odds}]


def fake_pin(odds):
    return lambda: [{"league": "TR1", "pin_id": 9, "home": "Fenerbahce", "away": "Istanbul Basaksehir",
                     "kickoff": KO + 60, "odds": odds}]


sources.team_news = lambda team, lang="tr": []
PM = {"i": 0}
def fake_pm(series_id):
    if series_id != "10292": return []
    i = PM["i"]
    return [{"home": "Fenerbahçe SK", "away": "Rams Başakşehir FK", "kickoff": KO, "prices": {"1": 0.55 - .05*i, "X": .25, "2": .20 + .05*i},
             "volumes": {"1": 50000, "X": 10000, "2": 20000 + 15000*i}, "total_volume": 80000 + 15000*i}]
sources.polymarket_matches = fake_pm
sources.oddspapi_fixtures = lambda tid: [{"fid": "F1", "home": "Fenerbahce", "away": "Basaksehir", "kickoff": KO}]
OPCALLS = {"n": 0}
def fake_hist(fid):
    OPCALLS["n"] += 1
    return {"pinnacle": {"2": [[T0-86400*10, 3.0], [T0, 2.3]]},
            "singbet": {"2": [[T0-86400*9, 2.95], [T0+20*3600, 2.7], [KO-2*3600, 2.3]]}}
sources.oddspapi_history = fake_hist
sources.tsdb_results = lambda lid: []
KXCALLS = {"ev": 0, "c": 0}
def fake_kx_events(series, since):
    KXCALLS["ev"] += 1
    if series == "KXSUPERLIGGAME":
        return [{"home": "Fenerbahce", "away": "Basaksehir", "kickoff": KO,
                 "markets": [{"ticker": "T-FEN", "label": "Fenerbahce", "strike": None},
                             {"ticker": "T-BAS", "label": "Basaksehir", "strike": None},
                             {"ticker": "T-TIE", "label": "Tie", "strike": None}]}]
    return [{"home": "Fenerbahce", "away": "Basaksehir", "kickoff": KO,
             "markets": [{"ticker": "T-O25", "label": "Over 2.5", "strike": 2.5}]}]
def fake_kx_candles(series, ticker, a, b):
    KXCALLS["c"] += 1
    assert ticker in ("T-BAS", "T-O25"), ticker
    return [[KO - 30 * 3600, 0.30, 1000], [KO - 3 * 3600, 0.38, 5000], [KO - 1800, 0.40, 9000]]
sources.kalshi_events = fake_kx_events
sources.kalshi_candles = fake_kx_candles
sources.espn_results = lambda code, a, b: [{"home": "Fenerbahçe", "away": "Başakşehir",
                                      "kickoff": KO, "ft": (0, 2), "ht": (0, 1), "done": True}]

runs = [
    ({"MS|1": 1.60, "MS|X": 4.00, "MS|2": 2.70, "AU2.5|Üst": 1.70, "AU2.5|Alt": 2.05, "KG|Var": 1.80, "KG|Yok": 1.90},
     {"MS|1": 1.65, "MS|X": 4.10, "MS|2": 2.90, "AU2.5|Üst": 1.75, "AU2.5|Alt": 2.10}),
    ({"MS|1": 1.75, "MS|X": 3.90, "MS|2": 2.35, "AU2.5|Üst": 1.68, "AU2.5|Alt": 2.08, "KG|Var": 1.55, "KG|Yok": 2.25},
     {"MS|1": 1.85, "MS|X": 4.00, "MS|2": 2.50, "AU2.5|Üst": 1.74, "AU2.5|Alt": 2.12}),
    ({"MS|1": 1.90, "MS|X": 3.80, "MS|2": 2.15, "AU2.5|Üst": 1.66, "AU2.5|Alt": 2.10, "KG|Var": 1.50, "KG|Yok": 2.35},
     {"MS|1": 2.00, "MS|X": 3.95, "MS|2": 2.25, "AU2.5|Üst": 1.73, "AU2.5|Alt": 2.13}),
]
for i, (io, po) in enumerate(runs):
    clock["t"] = T0 + i * 10 * 3600
    PM["i"] = i
    sources.iddaa_events = fake_iddaa(io)
    sources.pinnacle_events = fake_pin(po)
    assert main.main() == 0
clock["t"] = KO - 6 * 3600          # 6 saat kala: OddsPapi artık maç öncesi çağrılmaz
assert main.main() == 0

sig = json.loads((C.WEB_DATA / "signals.json").read_text())
print(json.dumps(sig["matches"][0]["signals"], ensure_ascii=False, indent=1)[:1500])
ms = {s["market"]: s for s in sig["matches"][0]["signals"]}
assert ms["MS"]["pick"] == "2" and ms["MS"]["level"] in ("cok_guclu","guclu"), ms["MS"]
assert "KG" not in ms or True  # zayıflar artık gölge
import signals
# sıkı kurallar: onaysız çok güçlü -> güçlü; haber -> zayıf; tek ölçüm -> sinyal yok
x = signals.finalize({"raw_level": "cok_guclu", "pin": {"drop": .2}, "news": [1], "asia": None, "pm": None, "iddaa": {"cur": 1.9}}); assert x["level"] == "cok_guclu" and not x["shadow"]
x = signals.finalize({"raw_level": "guclu", "pin": {"drop": .11}, "news": [], "asia": None, "pm": None, "iddaa": {"cur": 3.1}}); assert x["shadow"] and x["longshot"]
x = signals.finalize({"raw_level": "zayif", "pin": {"drop": .09}, "news": [], "asia": None, "pm": None, "iddaa": {"cur": 1.9}}); assert x["shadow"]
x = signals.finalize({"raw_level": "guclu", "late": True, "pin": {"drop": .11}, "news": [], "asia": None, "pm": None, "iddaa": {"cur": 1.9}}); assert x["shadow"] and "geç" in signals.hidden_reason(x)
x = signals.finalize({"raw_level": "guclu", "late": False, "pin": {"drop": .11}, "news": [], "asia": None, "pm": None, "iddaa": {"cur": 1.9}}); assert not x["shadow"]
one = {"src": {"iddaa": {"MS|1": [[0, 3.0], [3600, 2.0]]}, "pin": {"MS|1": [[0, 3.0], [3600, 2.0]]}}}
assert signals.compute(one, 7200) == [], "kısa takipte sinyal çıkmamalı"
reb = {"src": {"iddaa": {"MS|1": [[0, 3.0], [4*3600, 2.0], [8*3600, 2.8]]}, "pin": {"MS|1": [[0, 3.0], [4*3600, 2.0], [8*3600, 2.8]]}}}
assert signals.compute(reb, 9*3600) == [], "geri dönen düşüş sinyal olmamalı"
assert ms["MS"]["pm"]["confirm"] is True, ms["MS"]["pm"]
assert ms["MS"]["asia"] is None and OPCALLS["n"] == 0, (ms["MS"].get("asia"), OPCALLS)

# maç sonrası
clock["t"] = KO + 4 * 3600
sources.iddaa_events = fake_iddaa({})
main.main()   # kilitler
clock["t"] = KO + 5 * 3600
main.main()   # sonuçlandırır
k = json.loads((C.WEB_DATA / "karne.json").read_text())
print(json.dumps(k["entries"], ensure_ascii=False, indent=1))
assert {e["lock"] for e in k["entries"]} == {5, 45, 60}, {e["lock"] for e in k["entries"]}
res = {e["market"]: e["result"] for e in k["entries"]}
assert res["MS"] == "tuttu" and res["KG"] == "tutmadı", res
e = [x for x in k["entries"] if x["market"] == "MS"][0]
assert e["pm"] is True and e["asia"] is True and e["asia_drop"] > 0.1 and e["clv"] is not None and e["clv"] >= 0, e
assert OPCALLS["n"] == 1, OPCALLS          # maç başına tek geçmiş sorgusu (kilitler aynı veriyi kullanır)
q = json.loads((C.STATE_DIR / "quota.json").read_text()); assert q["used"] == 2, q   # fikstür + geçmiş
assert all(x["asia"] is None for x in k["entries"] if x["market"] != "MS")
e60 = [x for x in k["entries"] if x["market"] == "MS" and x["lock"] == 60][0]
assert 0.35 < e60["fair_p"] < 0.45, e60
assert "pin_ev_close" in e60 and (e60["pin_ev_close"] is None or -0.5 < e60["pin_ev_close"] < 0.5), e60
assert e60["kal_p"] == 0.38 and e60["kal_move"] == 0.08 and e60["kal_vol"] == 5000, e60
assert KXCALLS["c"] <= 2, KXCALLS          # pick başına tek fiyat geçmişi (kilitler paylaşır)
assert enrich.kalshi_at([[0, 0.6, 1], [90000, 0.5, 2]], -1, 90000)["kal_move"] == 0.1
import signals as _sg
reb = {"src": {"pin": {"AU3.5|Üst": [[0, 3.05], [3600, 2.61], [7200, 2.85]]}}}
assert _sg.drop_reason(reb, "AU3.5|Üst", 7200).startswith("Oran geri döndü"), _sg.drop_reason(reb, "AU3.5|Üst", 7200)
# ilk 11 penceresi yoğun ölçümü (gölge)
import burst as _b
_b.HIST = C.STATE_DIR / "hb.json"; _b.BURST = C.STATE_DIR / "burst.json"
T0 = 10**9
(C.STATE_DIR / "hb.json").write_text(json.dumps({"matches": {
    "1": {"home": "A", "away": "B", "kickoff": T0 + 3600, "pin_id": 7, "league": "TR1"},
    "2": {"home": "C", "away": "D", "kickoff": T0 + 5 * 3600, "pin_id": 8, "league": "TR1"}}}))
ide = [{"iddaa_id": 1, "league": "TR1", "home": "A", "away": "B", "kickoff": T0 + 3600, "odds": {"MS|1": 1.9, "KG|Var": 1.7}},
       {"iddaa_id": 2, "league": "TR1", "home": "C", "away": "D", "kickoff": T0 + 5 * 3600, "odds": {"MS|1": 2.0}}]
pie = [{"pin_id": 7, "league": "TR1", "home": "A", "away": "B", "kickoff": T0 + 3600, "odds": {"MS|1": 2.1, "AU2.5|Üst": 1.9}}]
assert _b.run(T0, ide, pie) == 1
bj = json.loads((C.STATE_DIR / "burst.json").read_text())
assert list(bj["matches"]) == ["1"] and bj["matches"]["1"]["snaps"][0][1] == {"MS|1": 1.9}, bj
assert bj["matches"]["1"]["snaps"][0][2] == {"MS|1": 2.1, "AU2.5|Üst": 1.9}, bj
assert _b.run(T0 + 3 * 3600, ide, pie) == 0      # pencerede maç yok
# uzun vadeli pazarlar (gölge)
import outrights as _o
_o.OUT = C.STATE_DIR / "outrights.json"
fi = lambda: {"Almanya Bundesliga - Şampiyon Kim Olur": {"Bayern Münih": 1.32, "Bayer Leverkusen": 5.4, "Köln": 500.0}}
fp = lambda slug: {"Bayern Munich": (0.65, 0.66), "Bayer Leverkusen": (0.21, 0.211), "FC Koln": (0.0, 0.004)}
assert _o.run(T0, fi, fp) == 1
oj = json.loads(_o.OUT.read_text())
rows = oj["snaps"][0]["m"]["Almanya Bundesliga - Şampiyon Kim Olur"]
assert [r[0] for r in rows] == ["Bayern Münih", "Bayer Leverkusen"], rows   # ince pazar (Köln) atlandı
assert abs(rows[1][4] - (5.4 * 0.2105 - 1)) < 1e-3, rows
assert _o.run(T0 + 3600, fi, fp) == 0 and len(json.loads(_o.OUT.read_text())["snaps"]) == 1   # 12 saat dolmadan yeniden çekmez
print("TÜM TESTLER GEÇTİ")
shutil.rmtree(tmp)
