import os
import random
from datetime import date, timedelta

import pandas as pd

random.seed(24)

# channel: (cpm in INR, ctr range, conversion-rate range)
PROFILES = {
    "Google":    (180, (0.030, 0.060), (0.05, 0.10)),
    "Instagram": (120, (0.010, 0.025), (0.02, 0.05)),
    "Facebook":  (110, (0.008, 0.020), (0.015, 0.04)),
    "Email":     (30,  (0.040, 0.090), (0.06, 0.12)),
    "YouTube":   (150, (0.006, 0.015), (0.01, 0.03)),
    "LinkedIn":  (350, (0.005, 0.012), (0.03, 0.07)),
}

rows = []
start = date(2026, 1, 1)
for i in range(1, 73):  # 72 rows
    ch = random.choice(list(PROFILES))
    cpm, ctr_r, cvr_r = PROFILES[ch]
    impressions = random.randint(20_000, 400_000)
    clicks = int(impressions * random.uniform(*ctr_r))
    conversions = int(clicks * random.uniform(*cvr_r))
    spend = round(impressions / 1000 * cpm * random.uniform(0.8, 1.2), 2)
    rows.append({
        "campaign_id": f"CMP{i:03d}",
        "channel": ch,
        "start_date": (start + timedelta(days=random.randint(0, 270))).isoformat(),
        "spend": spend,
        "impressions": impressions,
        "clicks": clicks,
        "conversions": conversions,
    })

# Edge cases
rows[5].update(clicks=0, conversions=0)                       # zero clicks
rows[11].update(impressions=0, clicks=0, conversions=0)       # spend but no impressions
rows[17].update(conversions=0)                                # clicks but zero conversions

os.makedirs("data", exist_ok=True)
pd.DataFrame(rows).to_csv("data/campaigns.csv", index=False)
print(f"Wrote data/campaigns.csv with {len(rows)} rows")
