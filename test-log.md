# Test Log

| Test # | Input | Expected | Actual (Pass/Fail) | Notes |
|---|---|---|---|---|
| 1 | Sample data (72 rows), open app | Preview, KPI table and charts load without errors | Pending | Normal |
| 2 | Sample data, click Executive summary | Summary of 200 words or fewer naming best/worst campaigns | Pending | Normal; check word count |
| 3 | Sample data, click Budget shift suggestions | 2-4 shifts, all channel names exist in the data | Pending | Normal |
| 4 | Sample data, click 5-slide outline | Exactly 5 slides, numbers match the KPI table | Pending | Normal |
| 5 | Sample data, click both download buttons | Two .md files download with the AI text | Pending | Normal |
| 6 | Row with clicks = 0 | CTR defined; conversion rate, CPC and cost per conversion show N/A | Pending | Edge case |
| 7 | Row with spend > 0 and impressions = 0 | CTR, conversion rate, CPC, cost per conversion all N/A; no crash | Pending | Edge case |
| 8 | Row with clicks > 0 and conversions = 0 | Cost per conversion N/A, listed last, excluded from best/worst | Pending | Edge case |
| 9 | Empty CSV file | st.error "file is empty" and app stops | Pending | Invalid input |
| 10 | CSV with wrong columns (e.g., no "spend") | st.error naming the missing column and app stops | Pending | Invalid input |
