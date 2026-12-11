import os, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for y in ["2022","2025","2026"]:
    r=requests.get(U,params=dict(serviceKey=K,strtYymm=y+"01",endYymm=y+("12" if y!="2026" else "10"),HsSgn="190230",sidoCd="11"),timeout=60)
    items=ET.fromstring(r.content).findall(".//item"); agg={}
    for i in items:
        agg[i.findtext("sggNm")]=agg.get(i.findtext("sggNm"),0)+float(i.findtext("expUsdAmt").replace(",","").strip() or 0)
    top=sorted(agg.items(),key=lambda x:-x[1])[:6]
    print("SEOUL",y,top)
