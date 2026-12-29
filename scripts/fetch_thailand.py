"""태국 톡신 관련 코드의 원산지별 월별 수입액 수집 (한국·아일랜드·독일).

출처: 태국 상무부 공개 API https://tradereport.moc.go.th/opendata/importharmonizecountries (키 불필요, 매월 20일 이후 갱신)
출력: docs/data/thailand-toxin.json  (금액: CIF USD, 수량: kg)

한국산은 톡신 전용 코드가 아니라 3002.49 '기타'와 3002.90 '기타'로 나뉘어 신고되므로 코드별로 따로 저장한다.
"""
import datetime as dt
import json
import os
import sys
import time

import requests

API = "https://tradereport.moc.go.th/api/importharmonizecountries"
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "thailand-toxin.json")
START_YEAR = 2022
CODES = {
    "30024900201": "Botulinal toxins",
    "30024900990": "3002.49 Other",
    "30029000990": "3002.90 Other",
}
COUNTRIES = ["KR", "IE", "DE"]
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (compatible; company-export-tracking; +https://taekyung1551.github.io/company-export-tracking/)"


def get(year, month, code):
    """해당 월의 국가 목록(금액 상위 10개국). 자료가 없으면 빈 목록."""
    for k in range(6):
        try:
            r = S.get(API, params={"year": year, "month": month, "hs_code": code, "limit": 10}, timeout=(20, 60))
            r.raise_for_status()
            js = r.json()
            if isinstance(js, list):
                return js
            raise ValueError(f"unexpected response: {str(js)[:120]}")
        except Exception as e:  # noqa: BLE001
            print(f"  retry {k + 1} {year}-{month:02d} {code}: {type(e).__name__}: {e}", flush=True)
            time.sleep(5 * (k + 1))
    raise RuntimeError(f"Thailand MOC request failed: {year}-{month} {code}")


def main():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    months = [(y, m) for y in range(START_YEAR, now.year + 1) for m in range(1, 13) if (y, m) < (now.year, now.month)]
    # 최신 공표월: HS 3002 전체 금액이 0보다 큰 마지막 달 (미공표 월은 금액 0인 목록으로 응답한다)
    while months and sum(float(x["value_usd"]) for x in get(*months[-1], "3002")) <= 0:
        months.pop()
    if len(months) < 48:
        sys.exit(f"공표월이 비정상적으로 적음 ({len(months)}) → 기존 파일 유지")
    latest = "%d-%02d" % months[-1]

    countries = {c: {code: {} for code in CODES} for c in COUNTRIES}
    for code in CODES:
        acc = {}
        for y, m in months:
            for x in get(y, m, code):
                c = x["country_code"]
                if c not in countries:
                    continue
                v, q = float(x["value_usd"]), float(x["quantity"])
                countries[c][code][f"{y}-{m:02d}"] = [round(v), round(q)]
                acc[c, y] = acc.get((c, y), 0) + v
                # API가 주는 연간 누계와 월별 합이 맞는지 확인 (빠진 달 탐지)
                if abs(float(x["acc_value_usd"]) - acc[c, y]) > max(50000, 0.02 * acc[c, y]):
                    print(f"  WARN {c} {code} {y}-{m:02d}: 월합 {acc[c, y]:,.0f} vs 누계 {float(x['acc_value_usd']):,.0f}", flush=True)
            time.sleep(0.2)
        print(code, {c: round(sum(v[0] for v in countries[c][code].values()) / 1e6, 2) for c in COUNTRIES}, flush=True)

    if not countries["IE"]["30024900201"] or not countries["KR"]["30024900990"]:
        sys.exit("핵심 계열이 비어 있음 → 기존 파일 유지")
    save(OUT, {"source": "태국 상무부 (MOC)", "latest_month": latest, "codes": CODES, "countries": countries}, now)


def save(path, data, now):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
        if {k: v for k, v in old.items() if k != "updated_at"} == data:
            print("no change:", data["latest_month"])
            return
    data["updated_at"] = now.strftime("%Y-%m-%d %H:%M KST")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("saved:", data["latest_month"])


if __name__ == "__main__":
    main()
