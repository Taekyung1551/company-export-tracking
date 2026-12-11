"""관세청 오픈API 검증 테스트 (GitHub Actions에서 실행). 인증키는 출력하지 않는다."""
import os
import sys
import xml.etree.ElementTree as ET

import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
if not KEY:
    sys.exit("DATA_GO_KR_KEY 가 비어 있습니다.")

SGG = "https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
NITEM = "https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList"


def get(url, params):
    r = requests.get(url, params=dict(params, serviceKey=KEY), timeout=60)
    root = ET.fromstring(r.content)
    return root.findtext(".//resultCode"), root.findtext(".//resultMsg"), root.findall(".//item")


def num(s):
    return float((s or "0").replace(",", "").strip() or 0)


for y in ["2022", "2025", "2026"]:
    end = "10" if y == "2026" else "12"
    code, msg, items = get(NITEM, {"strtYymm": f"{y}01", "endYymm": f"{y}{end}", "hsSgn": "901819"})
    tot = [i for i in items if i.findtext("year") == "총계"]
    rows = [i for i in items if i.findtext("year") != "총계"]
    s = sum(num(i.findtext("expDlr")) for i in rows)
    by_m = {}
    for i in rows:
        by_m[i.findtext("year")] = by_m.get(i.findtext("year"), 0) + num(i.findtext("expDlr"))
    print(f"NITEM {y}: code={code} rows={len(rows)} 총계exp={tot[0].findtext('expDlr') if tot else None} sum_rows={s:,.0f}")
    print("   monthly:", {k: f"{v:,.0f}" for k, v in sorted(by_m.items())})

    code, msg, items = get(SGG, {"strtYymm": f"{y}01", "endYymm": f"{y}{end}", "HsSgn": "901819", "sidoCd": "11"})
    g = {i.findtext("priodTitle"): i.findtext("expUsdAmt").strip() for i in items if "강남구" in (i.findtext("sggNm") or "")}
    print(f"SGG {y} 강남: code={code} {msg} n={len(items)}", g)
