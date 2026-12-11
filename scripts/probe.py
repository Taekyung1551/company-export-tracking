import os, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for cd,kw in [("51","원주"),("48","밀양"),("52","익산"),("45","익산")]:
    for y in ["2018","2022","2025"]:
        r=requests.get(U,params=dict(serviceKey=K,strtYymm=y+"01",endYymm=y+"12",HsSgn="210390",sidoCd=cd),timeout=60)
        root=ET.fromstring(r.content); items=root.findall(".//item")
        agg={}
        for i in items:
            n=i.findtext("sggNm")
            if kw in n: agg[n]=agg.get(n,0)+float(i.findtext("expUsdAmt").replace(",","").strip() or 0)
        print(cd,y,root.findtext(".//resultCode"),root.findtext(".//resultMsg"),len(items),agg)
