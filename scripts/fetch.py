"""관세청 오픈API로 트래커별 수출 데이터를 받아 docs/data/*.json 으로 저장한다.

- 지역(시군구): 관세청_시군구별 품목별 수출입실적 (HS 6단위, 금액 단위 천 달러 → 달러로 환산)
- 전국: 관세청_품목별 국가별 수출입실적 (국가코드 생략 시 전체 국가, 금액 단위 달러)
- 두 API 모두 1회 조회기간 1년 이내 → 연도별로 나눠 호출
- 매월 15일경 전월 확정치 공표 및 과거분 정정 → 매 실행마다 전체 기간을 다시 받는다

인증키는 환경변수 DATA_GO_KR_KEY (공공데이터포털 Decoding 키). 로그에 출력하지 않는다.
"""
import datetime as dt
import json
import os
import pathlib
import signal
import sys
import time
import xml.etree.ElementTree as ET

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
SGG_URL = "https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
NITEM_URL = "https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList"


def num(s):
    s = (s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


class ApiError(RuntimeError):
    pass


def _alarm(signum, frame):
    raise TimeoutError("응답 지연 120초 초과")


signal.signal(signal.SIGALRM, _alarm)


def call(url, params, tries=6):
    """관세청 API 호출. 서버가 연결을 자주 끊어 재시도(지수 백오프) + 호출 간 간격을 둔다."""
    for k in range(tries):
        try:
            time.sleep(0.4)
            # 서버가 응답을 끝내지 않고 붙잡는 경우가 있어 호출당 최대 120초로 강제 종료
            signal.alarm(120)
            try:
                r = requests.get(url, params=dict(params, serviceKey=KEY), timeout=(15, 60))
            finally:
                signal.alarm(0)
            root = ET.fromstring(r.content)
            code = root.findtext(".//resultCode")
            if code in ("00", "0"):
                return root.findall(".//item")
            msg = root.findtext(".//resultMsg")
            raise RuntimeError(f"resultCode={code} {msg}")
        except Exception as e:  # noqa: BLE001
            err = str(e).replace(KEY, "***") if KEY else str(e)
            print(f"  retry {k + 1}/{tries}: {err[:200]}")
            time.sleep(min(60, 5 * 2 ** k))
    raise ApiError(f"API 호출 실패: {url.split('/')[-1]} " + str({k: v for k, v in params.items() if k != 'serviceKey'}))


def periods(start_year, last_ym):
    """(시작년월, 종료년월) 목록. last_ym 까지."""
    out = []
    ly, lm = divmod(last_ym, 100)
    for y in range(start_year, ly + 1):
        out.append((f"{y}01", f"{y}{12 if y < ly else lm:02d}"))
    return out


def ym_key(s):  # '2026.01' -> '2026-01'
    return s.replace(".", "-")


def fetch_tracker(t, last_ym, from_year=None):
    region, national, sgg_months, by_country, names, nat_wgt = {}, {}, set(), {}, {}, {}
    regs = regions_of(t)
    by_region = {r["short"]: {} for r in regs}
    for s, e in periods(from_year or t["start_year"], last_ym):
        print(f"[{t['id']}] {s}~{e}")
        for sido in sorted({r["sido_cd"] for r in regs}):
            # 시군구 API는 HS 6단위만 지원 → 4단위 트래커는 sgg_hs 목록의 6단위 코드별로 받아 합산
            sgg_items = []
            for hs in t.get("sgg_hs") or [t["hs6"]]:
                sgg_items += call(SGG_URL, {"strtYymm": s, "endYymm": e, "HsSgn": hs, "sidoCd": sido})
            got = sorted({ym_key(i.findtext("priodTitle") or "") for i in sgg_items})
            print(f"  SGG sido={sido} rows={len(sgg_items)} months={got[0] if got else '-'}~{got[-1] if got else '-'} ({len(got)})")
            for it in sgg_items:
                sgg_months.add(ym_key(it.findtext("priodTitle") or ""))
                nm = (it.findtext("sggNm") or "").strip()
                for r in regs:
                    # 시 아래 행정구로 나뉘어 나오는 경우(예: '○○시 ○○구')도 합산
                    if r["sido_cd"] == sido and (nm == r["region"] or nm.startswith(r["region"] + " ")):
                        k = ym_key(it.findtext("priodTitle"))
                        v = round(num(it.findtext("expUsdAmt")) * 1000)
                        by_region[r["short"]][k] = by_region[r["short"]].get(k, 0) + v
                        region[k] = region.get(k, 0) + v
        for it in call(NITEM_URL, {"strtYymm": s, "endYymm": e, "hsSgn": t["hs6"]}):  # 4단위 코드도 조회 가능
            p = it.findtext("year") or ""
            if p == "총계" or "." not in p:
                continue
            v = round(num(it.findtext("expDlr")))
            national[ym_key(p)] = national.get(ym_key(p), 0) + v
            nat_wgt[ym_key(p)] = nat_wgt.get(ym_key(p), 0) + round(num(it.findtext("expWgt")))  # 순중량 kg
            cc = (it.findtext("statCd") or "").strip()
            if cc and cc != "-" and v:
                names[cc] = (it.findtext("statCdCntnKor1") or cc).strip()
                c = by_country.setdefault(cc, {})
                c[ym_key(p)] = c.get(ym_key(p), 0) + v
    # 두 API의 공표 시점이 다를 수 있어(전국이 먼저 나오는 경우) 둘 다 있는 월까지만 사용
    if t.get("national_only"):
        # 전국 전용 트래커: 지역 조회 없이 전국 수치를 그대로 사용
        region = dict(national)
        latest = max(national, default="") or None
    else:
        latest = min(max(sgg_months, default=""), max(national, default="")) or None
    return region, national, latest, by_country, names, by_region, nat_wgt


def regions_of(t):
    """단일 지역(sido_cd/region) 또는 복수 지역(regions 목록) 설정을 공통 형식으로."""
    if t.get("national_only"):
        return []
    if t.get("regions"):
        return t["regions"]
    return [{"sido_cd": t["sido_cd"], "region": t["region"], "short": t["region_short"]}]


def main():
    if not KEY:
        sys.exit("DATA_GO_KR_KEY 가 비어 있습니다.")
    trackers = json.loads((ROOT / "config" / "trackers.json").read_text(encoding="utf-8"))
    today = dt.date.today()
    # 아직 공표 전일 수 있는 이번 달은 제외하고, 데이터가 없는 월은 결과에 남지 않는다
    prev = today.replace(day=1) - dt.timedelta(days=1)
    last_ym = prev.year * 100 + prev.month

    (ROOT / "docs" / "data").mkdir(parents=True, exist_ok=True)
    index = []
    failed = []
    for t in trackers:
        path = ROOT / "docs" / "data" / f"{t['id']}.json"
        # 설정이 같고 저장본이 있으면 최근 2개년만 다시 받는다(관세청 정정은 주로 최근분). 설정이 바뀌면 전체 재수집
        # schema: 저장 구조가 바뀌면 올려서 전체 재수집 (2 = 전국 중량 추가)
        sig = json.dumps({"schema": 2} | {k: t.get(k) for k in ("hs6", "sgg_hs", "regions", "sido_cd", "region", "start_year", "national_only")},
                         ensure_ascii=False, sort_keys=True)
        saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        incremental = bool(saved) and saved.get("config_sig") == sig
        from_year = max(t["start_year"], last_ym // 100 - 1) if incremental else None
        print(f"[{t['id']}] {'incremental from ' + str(from_year) if incremental else 'full refresh'}")
        try:
            region, national, latest, by_country, names, by_region, nat_wgt = fetch_tracker(t, last_ym, from_year)
        except ApiError as e:
            # 한 트래커가 실패해도 나머지는 계속 업데이트. 실패한 트래커는 이전 저장본을 그대로 둔다
            print(f"::warning::[{t['id']}] 수집 실패, 이전 데이터 유지: {e}")
            failed.append(t["id"])
            if path.exists():
                old = json.loads(path.read_text(encoding="utf-8"))
                index.append({k: t.get(k, "") for k in ("id", "company", "product", "product_name", "region", "region_short", "hs6", "national_only")}
                             | {"latest_month": old.get("latest_month")})
            continue
        if incremental:
            cut = f"{from_year}-01"
            for m, v in saved.get("region_monthly", {}).items():
                if m < cut:
                    region.setdefault(m, v)
            for m, v in saved.get("national_monthly", {}).items():
                if m < cut:
                    national.setdefault(m, v)
            for m, v in saved.get("national_weight_monthly", {}).items():
                if m < cut:
                    nat_wgt.setdefault(m, v)
            for sh, mv in saved.get("region_breakdown", {}).items():
                for m, v in mv.items():
                    if m < cut:
                        by_region.setdefault(sh, {}).setdefault(m, v)
            for cc, o in saved.get("national_by_country", {}).items():
                names.setdefault(cc, o.get("name", cc))
                for m, v in o.get("monthly", {}).items():
                    if m < cut:
                        by_country.setdefault(cc, {}).setdefault(m, v)
        # API가 간헐적으로 최근 월을 빠뜨려 응답하는 경우가 있어, 이전 저장분보다 최신월이 후퇴하면 이전 값으로 보완
        if path.exists():
            old = json.loads(path.read_text(encoding="utf-8"))
            old_latest = old.get("latest_month")
            if old_latest and (latest is None or latest < old_latest):
                print(f"[{t['id']}] latest {latest} < saved {old_latest}: 누락 월은 이전 값 유지")
                for m, v in old.get("region_monthly", {}).items():
                    region.setdefault(m, v)
                for m, v in old.get("national_monthly", {}).items():
                    national.setdefault(m, v)
                for m, v in old.get("national_weight_monthly", {}).items():
                    nat_wgt.setdefault(m, v)
                for sh, mv in old.get("region_breakdown", {}).items():
                    for m, v in mv.items():
                        by_region.setdefault(sh, {}).setdefault(m, v)
                for cc, o in old.get("national_by_country", {}).items():
                    names.setdefault(cc, o.get("name", cc))
                    for m, v in o.get("monthly", {}).items():
                        by_country.setdefault(cc, {}).setdefault(m, v)
                latest = old_latest
        months = sorted(set(region) | set(national))
        out = {
            **t,
            "config_sig": sig,
            "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST"),
            "latest_month": latest,
            "unit": "USD (수출 FOB, 지역 데이터는 천 달러 단위 반올림)",
            "region_monthly": {m: region.get(m, 0) for m in months if m <= (latest or m)},
            "national_monthly": {m: national.get(m, 0) for m in months if m <= (latest or m)},
            # 전국 순중량(kg). 화면에는 표시하지 않고 단가($/kg) 계산에만 사용
            "national_weight_monthly": {m: nat_wgt.get(m, 0) for m in months if m <= (latest or m)},
            # 복수 지역일 때 지역별 내역 (단일 지역이면 비어 있음)
            "region_breakdown": {
                sh: {m: mv.get(m, 0) for m in months if m <= (latest or m)}
                for sh, mv in by_region.items()
            } if len(by_region) > 1 else {},
            # 전국(HS 6단위) 국가별 수출. 관세청 API에 시군구×국가 조합은 없음
            "national_by_country": {
                cc: {"name": names.get(cc, cc),
                     "monthly": {m: v for m, v in sorted(mv.items()) if m <= (latest or m)}}
                for cc, mv in sorted(by_country.items(), key=lambda kv: -sum(kv[1].values()))
            },
        }
        path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        index.append({k: t.get(k, "") for k in ("id", "company", "product", "product_name", "region", "region_short", "hs6", "national_only")} | {"latest_month": latest})
        print(f"[{t['id']}] saved, latest={latest}")

    (ROOT / "docs" / "data" / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    if failed:
        print(f"::warning::수집 실패 트래커(다음 예약 실행에서 재시도): {', '.join(failed)}")


if __name__ == "__main__":
    main()
