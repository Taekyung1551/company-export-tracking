import os, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for y in ["2022","2025","2026"]:
    r=requests.get(U,params=dict(serviceKey=K,strtYymm=y+"01",endYymm=y+"12" if y!="2026" else y+"10",HsSgn="300249",sidoCd="41"),timeout=60)
    root=ET.fromstring(r.content); items=root.findall(".//item")
    agg={}
    for i in items:
        n=i.findtext("sggNm")
        if "화성" in n: agg.setdefault(n,{})[i.findtext("priodTitle")]=i.findtext("expUsdAmt").strip()
    print("41",y,root.findtext(".//resultCode"),root.findtext(".//resultMsg"),len(items))
    for n,v in agg.items(): print("   ",n,v)
