"""브라질 톡신 코드(NCM) 국가별 월별 수입액 수집.

출처: Comex Stat (브라질 개발산업통상서비스부 MDIC) 공개 API
출력: docs/data/brazil-toxin.json  (금액: FOB USD, 중량: kg)

주의: API의 period는 '연도 범위 × 월 범위'로 해석된다. 2025-01~2026-11로 요청하면
2025년 12월이 빠지므로 반드시 01월~12월로 요청한다.
"""
import datetime as dt
import json
import os
import sys
import time

import requests

API = "https://api-comexstat.mdic.gov.br/general"
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "brazil-toxin.json")
START_YEAR = 2022
# 3002.49.92 = 인체용 톡신 등(2022년~). 3002.90.92 = 개정 전 코드로, 2022년 초 신고분이 남아 있어 합산한다.
NCMS = ["30024992", "30029092"]
MUST_HAVE = ["South Korea", "United Kingdom", "Germany", "Ireland"]


def request(method, url, **kw):
    for k in range(5):
        try:
            r = requests.request(method, url, timeout=(20, 90), **kw)
            r.raise_for_status()
            return r.json()["data"]
        except Exception as e:  # noqa: BLE001
            print(f"  retry {k + 1}: {type(e).__name__}: {e}", flush=True)
            time.sleep(15 * (k + 1))
    raise RuntimeError(f"Comex Stat request failed: {url}")


def main():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    upd = request("GET", f"{API}/dates/updated")
    latest = f"{int(upd['year'])}-{int(upd['monthNumber']):02d}"
    rows = request("POST", f"{API}?language=en", json={
        "flow": "import", "monthDetail": True,
        "period": {"from": f"{START_YEAR}-01", "to": f"{latest[:4]}-12"},
        "filters": [{"filter": "ncm", "values": NCMS}],
        "details": ["country", "ncm"], "metrics": ["metricFOB", "metricKG"],
    })["list"]

    countries = {}
    for r in rows:
        ym = f"{r['year']}-{int(r['monthNumber']):02d}"
        c = countries.setdefault(r["country"], {"fob": {}, "kg": {}})
        c["fob"][ym] = c["fob"].get(ym, 0) + int(r["metricFOB"])
        c["kg"][ym] = c["kg"].get(ym, 0) + int(r["metricKG"])

    # 비정상 응답이면 기존 파일을 유지한다
    months = {m for c in countries.values() for m in c["fob"]}
    want = {f"{y}-{m:02d}" for y in range(START_YEAR, int(latest[:4]) + 1) for m in range(1, 13)}
    missing = sorted(m for m in want if m <= latest and m not in months)
    lost = [c for c in MUST_HAVE if c not in countries]
    if missing or lost:
        sys.exit(f"응답 이상 (빠진 월 {missing}, 빠진 국가 {lost}) → 기존 파일 유지")

    data = {
        "source": "Comex Stat (브라질 MDIC)",
        "ncm": "3002.49.92",
        "latest_month": latest,
        "source_updated": upd["updated"],
        "countries": {k: {m: dict(sorted(v[m].items())) for m in ("fob", "kg")}
                      for k, v in sorted(countries.items())},
    }
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
        if {k: v for k, v in old.items() if k != "updated_at"} == data:
            print("no change:", latest)
            return
    data["updated_at"] = now.strftime("%Y-%m-%d %H:%M KST")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("latest:", latest, "countries:", len(countries), "rows:", len(rows))


if __name__ == "__main__":
    main()
