import os, time, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for y,e in [("2024","12"),("2025","12"),("2026","11")]:
    for k in range(5):
        try:
            r=requests.get(U,params=dict(serviceKey=K,strtYymm=y+"01",endYymm=y+e,HsSgn="300610",sidoCd="28"),timeout=(15,60)); items=ET.fromstring(r.content).findall(".//item"); break
        except Exception as ex:
            print("retry",ex); time.sleep(5); items=[]
    agg={}
    for i in items:
        n=i.findtext("sggNm"); agg[n]=agg.get(n,0)+float(i.findtext("expUsdAmt").replace(",","").strip() or 0)
    print("INC",y,sorted([(n,round(v)) for n,v in agg.items() if v],key=lambda x:-x[1]))
