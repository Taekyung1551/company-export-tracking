"""한국관광 데이터랩 '의료관광 현황' 진료과목별 × 국가별 외국인 의료소비액(월별) 수집.

출처: https://datalab.visitkorea.or.kr/datalab/portal/theme/getMedicalTourSearch.do
(해외발급 신용카드 결제 기반, 한국관광공사). 화면 차트가 쓰는 JSON 엔드포인트를 그대로 호출한다.
출력: docs/data/medical-tour.json  (금액 단위: 백만원)
"""
import json, os, sys, time, datetime as dt
import requests

URL = "https://datalab.visitkorea.or.kr/visualize/getTempleteData.do"
PAGE = "https://datalab.visitkorea.or.kr/datalab/portal/theme/getMedicalTourSearch.do?callYn=Y&tabDiv=3"
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "medical-tour.json")
START_YM = "202001"

# 데이터랩 화면의 국가 버튼 목록 (000 = 글로벌 합계, 999 = 기타)
COUNTRIES = [
    ("000", "글로벌"), ("392", "일본"), ("156", "중국"), ("840", "미국"), ("158", "대만"),
    ("344", "홍콩"), ("702", "싱가포르"), ("764", "태국"), ("704", "베트남"), ("360", "인도네시아"),
    ("458", "말레이시아"), ("608", "필리핀"), ("496", "몽골"), ("398", "카자흐스탄"), ("643", "러시아"),
    ("356", "인도"), ("682", "사우디아라비아"), ("784", "아랍에미리트"), ("792", "튀르키예"),
    ("826", "영국"), ("276", "독일"), ("250", "프랑스"), ("124", "캐나다"), ("484", "멕시코"),
    ("036", "호주"), ("999", "기타"),
]

S = requests.Session()
S.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; company-export-tracking; +https://taekyung1551.github.io/company-export-tracking/)",
    "Referer": PAGE, "X-Requested-With": "XMLHttpRequest",
})


def post(data):
    for k in range(5):
        try:
            r = S.post(URL, data=data, timeout=(15, 60))
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            print(f"  retry {k + 1}: {type(e).__name__}: {e}", flush=True)
            time.sleep(min(60, 5 * 2 ** k))
    raise RuntimeError("datalab request failed")


def main():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    end_ym = now.strftime("%Y%m")
    try:
        S.get(PAGE, timeout=(15, 60))  # 세션 쿠키
    except Exception as e:  # noqa: BLE001
        print("page warmup failed:", e)

    cats, out = set(), []
    for cd, name in COUNTRIES:
        js = post({"qid": "BY_TH_MEDIC_003_001_AMT", "NAT_CD": cd, "SGG_CD": "", "SGG_NM": "",
                   "BASE_YM1": START_YM, "BASE_YM2": end_ym, "srchAreaDate": "1", "tabDiv": "3"})
        monthly = {}
        for row in js.get("list", []):
            ym, cat, amt = row["BASE_YM"], row["KTO_CATE_SCLS_NM"], row.get("CARD_COMPT_AMT_SUM") or 0
            cats.add(cat)
            monthly.setdefault(f"{ym[:4]}-{ym[4:]}", {})[cat] = round(amt / 1e6, 1)  # 원 → 백만원
        print(f"{cd} {name}: {len(monthly)} months", flush=True)
        out.append({"cd": cd, "name": name, "monthly": dict(sorted(monthly.items()))})
        time.sleep(0.5)

    glob = out[0]["monthly"]
    if len(glob) < 24:
        sys.exit(f"글로벌 데이터가 비정상적으로 적음 ({len(glob)}개월) → 기존 파일 유지")
    order = ["성형외과", "피부과", "약국", "대학/종합병원", "치과", "안과", "한의학과", "한약방"]
    data = {
        "source": "한국관광 데이터랩 · 의료관광 현황 (해외발급 신용카드 의료 소비액)",
        "unit": "백만원",
        "categories": [c for c in order if c in cats] + sorted(cats - set(order)),
        "latest_month": max(glob),
        "updated_at": now.strftime("%Y-%m-%d %H:%M KST"),
        "countries": out,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("latest:", data["latest_month"])


if __name__ == "__main__":
    main()
