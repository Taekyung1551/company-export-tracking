"""관세청 오픈API 연결 테스트 (GitHub Actions에서 실행).

인증키는 환경변수 DATA_GO_KR_KEY(Decoding 키)에서 읽으며, 출력하지 않는다.
"""
import os
import sys
import xml.etree.ElementTree as ET

import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
if not KEY:
    sys.exit("DATA_GO_KR_KEY 가 비어 있습니다.")

URL = "https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList"
params = {
    "serviceKey": KEY,
    "strtYymm": "202501",
    "endYymm": "202512",
    "hsSgn": "9018198000",  # 인바디(체성분분석기) 포함 HS10
    "cntyCd": "US",
}

try:
    r = requests.get(URL, params=params, timeout=30)
except Exception as e:  # 네트워크 차단 등
    print(f"[FAIL] 요청 실패: {type(e).__name__}: {e}")
    sys.exit(1)

print(f"HTTP {r.status_code}, {len(r.content)} bytes")
body = r.text.replace(KEY, "***")
try:
    root = ET.fromstring(r.content)
except ET.ParseError:
    print("[FAIL] XML 아님. 응답 앞부분:")
    print(body[:800])
    sys.exit(1)

code = root.findtext(".//resultCode")
msg = root.findtext(".//resultMsg")
items = root.findall(".//item")
print(f"resultCode={code} resultMsg={msg} items={len(items)}")
for it in items[:13]:
    print({c.tag: c.text for c in it})

if code not in ("00", "0", "000"):
    print(body[:800])
    sys.exit(1)
print("[OK] API 호출 성공")
