import os, time, xml.etree.ElementTree as ET, requests
K=os.environ["DATA_GO_KR_KEY"]
U="https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"
for k in range(5):
    try:
        r=requests.get(U,params=dict(serviceKey=K,strtYymm="202611",endYymm="202611",HsSgn="300249",sidoCd="43"),timeout=(15,60)); break
    except Exception as e:
        print("retry",e); time.sleep(5)
root=ET.fromstring(r.content)
for it in root.findall(".//item")[:3]:
    print("ITEM",{c.tag:c.text for c in it})
print("RAW", r.text[:1500].replace(K,"***"))
