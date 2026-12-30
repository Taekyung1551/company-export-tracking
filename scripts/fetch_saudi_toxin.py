"""사우디아라비아 보툴리눔 톡신(HS 300249) 수입 — 미러 통계(수출국 측 '사우디향 수출') 월별.

- EU 27개국: Eurostat Comext DS-045409 (월별, EUR → 월평균 EUR/USD 환율로 USD 환산, 인증키 불필요)
- 한국: 관세청 품목별 국가별 수출입실적 (docs/data/medytox.json 의 national_by_country.SA 재사용)
- 그 외(미국·영국·스위스·일본·중국 등): UN Comtrade 월별 API (환경변수 COMTRADE_KEY 가 있을 때만)
출력: docs/data/saudi-toxin.json (단위 USD)
"""
import json, os, time, datetime as dt
import requests

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "docs", "data", "saudi-toxin.json")
START = "2022-01"
HS = "300249"
EU = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT",
      "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
NAMES = {"NL": "네덜란드", "IE": "아일랜드", "DE": "독일", "FR": "프랑스", "DK": "덴마크", "BE": "벨기에",
         "ES": "스페인", "IT": "이탈리아", "AT": "오스트리아", "SE": "스웨덴", "KR": "한국", "US": "미국",
         "GB": "영국", "CH": "스위스", "JP": "일본", "CN": "중국", "CZ": "체코", "PL": "폴란드", "HU": "헝가리", "PT": "포르투갈"}
COMTRADE = {"842": "US", "826": "GB", "756": "CH", "392": "JP", "156": "CN"}
COMEXT = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
FXURL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ert_bil_eur_m"


def get(url, params=None, headers=None):
    for k in range(5):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=(15, 120))
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            print(f"  retry {k + 1}: {type(e).__name__}: {e}", flush=True)
            time.sleep(min(60, 5 * 2 ** k))
    raise RuntimeError(f"request failed: {url}")


def jsonstat_series(j, key_dim):
    """JSON-stat → {key: {YYYY-MM: value}} (key_dim 외 나머지 차원은 크기 1 가정, time 은 마지막)."""
    ids, size = j["id"], j["size"]
    cats = {d: list(j["dimension"][d]["category"]["index"]) for d in ids}
    out = {}
    for flat, v in j.get("value", {}).items():
        i, idx = int(flat), {}
        for d, s in zip(reversed(ids), reversed(size)):
            idx[d] = cats[d][i % s]
            i //= s
        out.setdefault(idx[key_dim], {})[idx["time"]] = v
    return out


def eurostat():
    params = [("freq", "M"), ("partner", "SA"), ("product", HS), ("flow", "2"),
              ("indicators", "VALUE_IN_EUROS"), ("sinceTimePeriod", START), ("format", "JSON")]
    params += [("reporter", r) for r in EU]
    eur = jsonstat_series(get(COMEXT, params), "reporter")
    fx = jsonstat_series(get(FXURL, {"currency": "USD", "statinfo": "AVG", "sinceTimePeriod": START,
                                     "format": "JSON"}), "currency")["USD"]
    last_fx = fx[max(fx)]
    usd = {r: {m: round(v * fx.get(m, last_fx)) for m, v in s.items() if v} for r, s in eur.items()}
    return {r: s for r, s in usd.items() if s}


def korea():
    d = json.load(open(os.path.join(BASE, "docs", "data", "medytox.json"), encoding="utf-8"))
    sa = d.get("national_by_country", {}).get("SA", {}).get("monthly", {})
    return {m: v for m, v in sa.items() if m >= START and v}, d.get("latest_month")


def comtrade(key):
    out = {}
    now = dt.date.today()
    for y in range(int(START[:4]), now.year + 1):
        periods = ",".join(f"{y}{m:02d}" for m in range(1, 13) if (y, m) < (now.year, now.month))
        js = get("https://comtradeapi.un.org/data/v1/get/C/M/HS",
                 {"reporterCode": ",".join(COMTRADE), "period": periods, "partnerCode": "682",
                  "cmdCode": HS, "flowCode": "X", "customsCode": "C00", "motCode": "0", "partner2Code": "0"},
                 {"Ocp-Apim-Subscription-Key": key})
        for r in js.get("data", []):
            cc = COMTRADE.get(str(r["reporterCode"]))
            p = str(r["period"])
            if cc and r.get("primaryValue"):
                out.setdefault(cc, {})[f"{p[:4]}-{p[4:]}"] = round(r["primaryValue"])
        time.sleep(2)
    return out


def main():
    series, notes = {}, {}
    for cc, s in eurostat().items():
        series[cc] = ("Eurostat", s)
    kr, kr_latest = korea()
    series["KR"] = ("관세청", kr)
    key = os.environ.get("COMTRADE_KEY")
    if key:
        try:
            for cc, s in comtrade(key).items():
                series[cc] = ("UN Comtrade", s)
        except Exception as e:  # noqa: BLE001
            print("::warning::Comtrade 수집 실패:", e)
            notes["comtrade"] = "수집 실패"
    else:
        notes["comtrade"] = "인증키 없음 → 미국·영국·스위스·일본·중국 미포함"
    latest = {}
    for cc, (src, s) in series.items():
        if s:
            latest[src] = max(latest.get(src, ""), max(s))
    if kr_latest:
        latest["관세청"] = kr_latest  # 사우디향 0인 달은 행이 없으므로 관세청 전체 최신월 사용
    countries = [{"cc": cc, "name": NAMES.get(cc, cc), "source": src, "monthly": dict(sorted(s.items()))}
                 for cc, (src, s) in series.items() if s]
    countries.sort(key=lambda c: -sum(c["monthly"].values()))
    data = {"hs6": HS, "unit": "USD", "start": START, "latest_by_source": latest, "notes": notes,
            "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST"),
            "countries": countries}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    for c in countries:
        print(c["cc"], c["source"], len(c["monthly"]), round(sum(c["monthly"].values()) / 1e6, 1), "M")
    print("latest:", latest)


if __name__ == "__main__":
    main()
