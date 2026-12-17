import json, time
from agent import memory, BANK

START = 1

with open("data/deploys.json", encoding="utf-8") as f:
    records = json.load(f)

for i, record in enumerate(records[START - 1:], START):
    for attempt in range(3):
        try:
            memory().retain(bank_id=BANK, content=json.dumps(record))
            print(f"Seeded {i}/{len(records)}")
            break
        except Exception as e:
            print(f"Record {i} failed: {e}. Retrying...")
            time.sleep(10)
    else:
        print(f"Stopped. Set START = {i} and run again.")
        break