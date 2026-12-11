import os, time, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
agg={}
for cd in ["11","26","27","28","29","30","31","36","41","51","43","44","52","46","12","47","48","50"]:
    for k in range(4):
        try:
            r=requests.get(U,params=dict(serviceKey=K,strtYymm="202501",endYymm="202512",HsSgn="190230",sidoCd=cd),timeout=60); items=ET.fromstring(r.content).findall(".//item"); break
        except Exception as e:
            print("retry",cd,type(e).__name__); time.sleep(5); items=[]
    for i in items:
        n=i.findtext("sggNm"); agg[n]=agg.get(n,0)+float(i.findtext("expUsdAmt").replace(",","").strip() or 0)
tot=sum(agg.values())
print("TOP total(k$)", round(tot))
for n,v in sorted(agg.items(),key=lambda x:-x[1])[:20]: print("TOP", n, round(v), f"{v/tot:.1%}")
