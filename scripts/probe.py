import os, time, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
SGG="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
NIT="https://apis.data.go.kr/1220000/nitemtrade/getNitemtradeList"
def get(u,p):
    for k in range(4):
        try:
            r=requests.get(u,params=dict(p,serviceKey=K),timeout=90); root=ET.fromstring(r.content); return root
        except Exception as e:
            print("retry",type(e).__name__); time.sleep(5)
for hs in ["902212","902213","902214","902219","902221","902229","902230","902290"]:
    out=[]
    for y in ["2018","2022","2025"]:
        root=get(SGG,dict(strtYymm=y+"01",endYymm=y+"12",HsSgn=hs,sidoCd="51"))
        v=sum(float(i.findtext("expUsdAmt").replace(",","").strip() or 0) for i in root.findall(".//item") if "춘천" in (i.findtext("sggNm") or ""))
        out.append((y,round(v)))
    print("HS",hs,out)
for hs in ["9022","902214"]:
    root=get(NIT,dict(strtYymm="202501",endYymm="202512",hsSgn=hs))
    items=root.findall(".//item")
    codes=sorted({i.findtext("hsCd") for i in items})
    tot=[i.findtext("expDlr") for i in items if i.findtext("year")=="총계"]
    print("NIT",hs,root.findtext(".//resultCode"),len(items),codes[:12],tot)
