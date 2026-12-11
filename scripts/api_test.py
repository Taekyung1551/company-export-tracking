"""관세청 오픈API 탐색 테스트 (GitHub Actions에서 실행). 인증키는 출력하지 않는다."""
import os
import sys
import xml.etree.ElementTree as ET

import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
if not KEY:
    sys.exit("DATA_GO_KR_KEY 가 비어 있습니다.")

SGG = "https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
NITEM = "https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList"


def call(label, url, params, show=40):
    print(f"\n===== {label} =====")
    p = dict(params, serviceKey=KEY)
    try:
        r = requests.get(url, params=p, timeout=60)
    except Exception as e:
        print(f"요청 실패: {type(e).__name__}: {e}")
        return
    print(f"HTTP {r.status_code}, {len(r.content)} bytes")
    try:
        root = ET.fromstring(r.content)
    except ET.ParseError:
        print(r.text.replace(KEY, "***")[:600])
        return
    print("resultCode=", root.findtext(".//resultCode"), "resultMsg=", root.findtext(".//resultMsg"),
          "totalCount=", root.findtext(".//totalCount"))
    items = root.findall(".//item")
    print("items:", len(items))
    for it in items[:show]:
        print({c.tag: c.text for c in it})


# 1) 시군구: 서울(11 추정) HS 901819, 2026.01~10
call("SGG seoul 11 / 2026", SGG, {"strtYymm": "202601", "endYymm": "202610", "HsSgn": "901819", "sidoCd": "11"}, show=80)
# 2) 시군구: 기간 2년 허용 여부
call("SGG seoul 11 / 2024.01~2026.10", SGG, {"strtYymm": "202401", "endYymm": "202610", "HsSgn": "901819", "sidoCd": "11"}, show=5)
# 3) 품목별 국가별: 국가코드 생략 시 전국합계 여부
call("NITEM no country / HS6", NITEM, {"strtYymm": "202601", "endYymm": "202610", "hsSgn": "901819"}, show=15)
call("NITEM no country / HS10", NITEM, {"strtYymm": "202601", "endYymm": "202610", "hsSgn": "9018198000"}, show=15)
