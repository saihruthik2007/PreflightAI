import json
from agent import memory, BANK

with open("data/deploys.json", encoding="utf-8") as f:
    records = json.load(f)

client = memory()
for i, record in enumerate(records, 1):
    client.retain(bank_id=BANK, content=json.dumps(record))
    print(f"Seeded {i}/{len(records)}")