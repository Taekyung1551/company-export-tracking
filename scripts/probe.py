import os, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for cd in ["43","33"]:
    for y in ["2022","2026"]:
        r=requests.get(U,params=dict(serviceKey=K,strtYymm=y+"01",endYymm=y+"12" if y!="2026" else y+"10",HsSgn="300249",sidoCd=cd),timeout=60)
        root=ET.fromstring(r.content); items=root.findall(".//item")
        names=sorted({i.findtext("sggNm") for i in items})
        print(cd,y,root.findtext(".//resultCode"),root.findtext(".//resultMsg"),len(items),names)
        agg={}
        for i in items:
            n=i.findtext("sggNm")
            if "청주" in n: agg[n]=agg.get(n,0)+float(i.findtext("expUsdAmt").replace(",","").strip() or 0)
        print("   청주:",agg)
