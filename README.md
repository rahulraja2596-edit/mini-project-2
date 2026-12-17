# Marketing Campaign Performance Reporter

## Problem and Dataset Source
Marketing teams need a quick, ranked view of which campaigns and channels worked.
Dataset: synthetic `data/campaigns.csv` (72 rows) created by `generate_data.py`.
Columns: campaign_id, channel, start_date, spend (INR), impressions, clicks, conversions.

## AI Workflow and Prompts
1. User uploads CSV (or uses sample data) and the app validates and cleans it.
2. pandas computes CTR, conversion rate, cost per click and cost per conversion.
   Zero denominators show N/A.
3. Only a small computed subset (best/worst campaigns, channel table) is sent to the AI.
4. The AI writes an executive summary, budget shift suggestions (JSON, validated against
   real channel names) and a 5-slide outline.
All prompts are in `prompts/prompts.md` and as constants at the top of `app.py`.

## Model Used
openai/gpt-oss-20b via the Groq API.

## Test Results
See `test-log.md` (10 tests: 5 normal, 3 edge cases, 2 invalid inputs).
Summary: __ passed / __ failed. (fill in after running)

## Improvement and Re-test
- Change made (one prompt change only): ______
- Before: ______
- After re-test: ______
- Did it help? (honest answer): ______

## Responsible AI Checks
- All KPIs computed by pandas; the AI never recalculates.
- Divide-by-zero cases show N/A, not invented values.
- Only needed rows and columns are sent to the AI, never the full CSV.
- AI shifts are validated against real channel names; invalid output triggers a warning.
- Recommendations are labelled as suggestions, not guarantees.
- Synthetic data only; no personal or confidential data.
- API key is read from secrets or environment, never committed.

### Hand verification of 3 KPIs
Replace with one real row from your CSV and check it against the app.
Example row: spend 25,000; impressions 100,000; clicks 2,000; conversions 100.
- CTR = 2,000 / 100,000 x 100 = 2.00%
- Cost per click = 25,000 / 2,000 = 12.50
- Cost per conversion = 25,000 / 100 = 250.00

## Live App Link
(Streamlit Community Cloud URL here; add GROQ_API_KEY under the app's Secrets)
