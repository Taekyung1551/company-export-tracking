import os, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for cd in ["42","51"]:
    for y in ["2018","2022","2023","2024","2026"]:
        r=requests.get(U,params=dict(serviceKey=K,strtYymm=y+"01",endYymm=y+"12" if y!="2026" else y+"10",HsSgn="300249",sidoCd=cd),timeout=60)
        root=ET.fromstring(r.content); items=root.findall(".//item")
        names=sorted({i.findtext("sggNm") for i in items})
        ch=[(i.findtext("priodTitle"),i.findtext("expUsdAmt").strip()) for i in items if "춘천" in (i.findtext("sggNm") or "")]
        print(cd,y,root.findtext(".//resultCode"),root.findtext(".//resultMsg"),len(items),names[:6], "춘천:",ch[:3], len(ch))
