# Prompts used (model: openai/gpt-oss-20b via Groq)

Placeholder {DATA} is replaced in code with JSON of pandas-computed values only.

## SUMMARY_PROMPT (v1)
You are a marketing analyst writing for executives.
Using ONLY the KPI data below, write an executive summary of the best and worst campaigns.
- Maximum 200 words, plain text.
- Name campaigns by campaign_id and channel.
- Quote numbers exactly as given. Never recalculate or invent any metric.
- 'N/A' means the metric is undefined; do not estimate it.
- Do not promise outcomes.
Data sent: overall totals, best 5 and worst 5 campaigns by cost per conversion.

## BUDGET_PROMPT (v1)
You are a marketing analyst. Using ONLY the channel KPI data below, suggest 2 to 4 budget shifts
between channels, each with a short reason.
- Return strict raw JSON only: a list of objects with keys "from_channel", "to_channel", "reason".
- No code fences, no text outside the JSON.
- Use only channel names that appear in the data, exactly as written.
- Quote numbers exactly as given; never recalculate or invent any metric.
- Treat 'N/A' as unknown; do not estimate it.
- These are suggestions, not guarantees.
Data sent: overall totals and the channel KPI table.

## SLIDES_PROMPT (v1)
You are a marketing analyst preparing a review meeting.
Using ONLY the KPI data below, create a 5-slide outline in Markdown.
- Exactly 5 slides. Each starts with '## Slide N: <title>' followed by 3 short bullets.
- Suggested flow: overview, best campaigns, worst campaigns, channel comparison, next steps.
- Quote numbers exactly as given. Never recalculate or invent any metric.
- 'N/A' means undefined; do not estimate it.
- Phrase next steps as suggestions, not guarantees.
Data sent: overall totals, channel KPI table, best 3 and worst 3 campaigns.

## Prompt change for re-test (ONE change only)
Record here the single change you make (for example: add "Start with one sentence naming the
single best campaign" to SUMMARY_PROMPT), label it v2, and note the result in README.md.
