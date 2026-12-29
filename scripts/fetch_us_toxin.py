"""미국의 한국산 HS 300249 월별 수입액 수집.

출처: UN Comtrade 공개 미리보기 API (미국 신고치, 키 불필요, 1회 1개월)
출력: docs/data/us-toxin.json  (금액: 과세가격 FOB USD, 중량: kg)

미국은 톡신과 다른 품목이 한 코드에 섞여 국가별 비교가 불가능하므로 한국산만 저장한다.
"""
import datetime as dt
import json
import os
import sys
import time

import requests

from fetch_thailand import save

API = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "us-toxin.json")
START_YEAR = 2023  # 2022년은 코드 신설 초기로 1월 자료와 중량이 없다


def get(period):
    params = {"reporterCode": 842, "period": period, "cmdCode": "300249", "flowCode": "M",
              "partner2Code": 0, "customsCode": "C00", "motCode": 0}
    for k in range(8):
        try:
            r = requests.get(API, params=params, timeout=(20, 90))
            if r.status_code == 429:
                time.sleep(10 + 5 * k)
                continue
            r.raise_for_status()
            return {x["partnerCode"]: x for x in r.json()["data"]}
        except Exception as e:  # noqa: BLE001
            print(f"  retry {k + 1} {period}: {type(e).__name__}: {e}", flush=True)
            time.sleep(10 * (k + 1))
    raise RuntimeError(f"Comtrade request failed: {period}")


def main():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    fob, kg = {}, {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
        fob, kg = old["fob"], old["kg"]
    latest = max(fob, default=None)
    for y in range(START_YEAR, now.year + 1):
        for m in range(1, 13):
            ym = f"{y}-{m:02d}"
            if (y, m) >= (now.year, now.month) or (ym in fob and y < now.year - 1):
                continue  # 확정된 과거 연도는 다시 받지 않는다
            rows = get(f"{y}{m:02d}")
            if 0 not in rows:  # 세계 합계가 없으면 아직 공표 전
                if latest and ym <= latest:
                    sys.exit(f"{ym} 자료가 사라짐 → 기존 파일 유지")
                print("not published:", ym, flush=True)
                continue
            k = rows.get(410)
            fob[ym] = round(k["fobvalue"] or 0) if k else 0
            kg[ym] = round(k["netWgt"] or 0) if k else 0
            time.sleep(2)
    ms = sorted(fob)
    want = [f"{y}-{m:02d}" for y in range(START_YEAR, now.year + 1) for m in range(1, 13) if f"{y}-{m:02d}" <= ms[-1]]
    if ms != want:
        sys.exit(f"중간에 빠진 월이 있음 {sorted(set(want) - set(ms))} → 기존 파일 유지")
    save(OUT, {"source": "UN Comtrade (미국 신고)", "hs6": "300249", "latest_month": ms[-1],
               "fob": {k: fob[k] for k in ms}, "kg": {k: kg[k] for k in ms}}, now)
    for y in range(START_YEAR, now.year + 1):
        print(y, f"{sum(v for k, v in fob.items() if k[:4] == str(y)):,}")


if __name__ == "__main__":
    main()
