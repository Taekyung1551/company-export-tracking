"""data/manual/us_sea_shipments_importyeti.csv → docs/data/us-shipments.json (대시보드용)."""
import csv, json, os, collections
base = os.path.join(os.path.dirname(__file__), "..")
rows = list(csv.DictReader(open(os.path.join(base, "data/manual/us_sea_shipments_importyeti.csv"), encoding="utf-8")))
out = collections.OrderedDict()
for r in rows:
    c = out.setdefault(r["company"], {"source": r["source"], "captured_at": r["captured_at"], "monthly": {}})
    c["monthly"][r["month"]] = int(r["sea_shipments"])
meta = {"InBody": {"label": "인바디", "teu_per_shipment": 2.75},
        "Tanita": {"label": "타니타", "teu_per_shipment": 1.97},
        "Seca": {"label": "세카", "teu_per_shipment": 1.97}}
data = {"synced": "2026-12-24", "note": "ImportYeti(원천: 미국 CBP 해상 적하목록) 수출자 프로필 월별 해상 B/L 건수. 해상만 포함.",
        "companies": [{"id": k, **meta.get(k, {"label": k}), **v} for k, v in out.items()]}
json.dump(data, open(os.path.join(base, "docs/data/us-shipments.json"), "w", encoding="utf-8"), ensure_ascii=False)
print([(c["id"], sum(c["monthly"].values())) for c in data["companies"]])
