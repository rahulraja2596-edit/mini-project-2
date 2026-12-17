import json
import os

import pandas as pd
import streamlit as st
from groq import Groq

# ---------- Constants ----------
MODEL = "openai/gpt-oss-20b"
SAMPLE_PATH = "data/campaigns.csv"
REQUIRED_COLS = ["campaign_id", "channel", "start_date", "spend",
                 "impressions", "clicks", "conversions"]
NUM_COLS = ["spend", "impressions", "clicks", "conversions"]
KPI_COLS = ["ctr_pct", "conv_rate_pct", "cost_per_click", "cost_per_conversion"]

# ---------- Prompts (all prompts live here) ----------
SUMMARY_PROMPT = """You are a marketing analyst writing for executives.
Using ONLY the KPI data below, write an executive summary of the best and worst campaigns.
Rules:
- Maximum 200 words, plain text.
- Name campaigns by campaign_id and channel.
- Quote numbers exactly as given. Never recalculate or invent any metric.
- 'N/A' means the metric is undefined; do not estimate it.
- Do not promise outcomes.

KPI DATA:
{DATA}"""

BUDGET_PROMPT = """You are a marketing analyst. Using ONLY the channel KPI data below,
suggest 2 to 4 budget shifts between channels, each with a short reason.
Rules:
- Return strict raw JSON only: a list of objects with keys "from_channel", "to_channel", "reason".
- No code fences, no text outside the JSON.
- Use only channel names that appear in the data, exactly as written.
- Quote numbers exactly as given; never recalculate or invent any metric.
- Treat 'N/A' as unknown; do not estimate it.
- These are suggestions, not guarantees.

CHANNEL KPI DATA:
{DATA}"""

SLIDES_PROMPT = """You are a marketing analyst preparing a review meeting.
Using ONLY the KPI data below, create a 5-slide outline in Markdown.
Rules:
- Exactly 5 slides. Each starts with a line '## Slide N: <title>' followed by 3 short bullets.
- Suggested flow: overview, best campaigns, worst campaigns, channel comparison, next steps.
- Quote numbers exactly as given. Never recalculate or invent any metric.
- 'N/A' means undefined; do not estimate it.
- Phrase next steps as suggestions, not guarantees.

KPI DATA:
{DATA}"""

RESPONSIBLE_NOTE = ("All KPIs are computed by pandas. The AI only writes text from the computed table. "
                    "Recommendations are suggestions, not guarantees. Review all AI output before use. "
                    "Use synthetic data only.")


# ---------- Helpers ----------
def get_api_key():
    """Read key from st.secrets, env var, or a local .env file. Never hardcoded."""
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        key = None
    if not key:
        key = os.getenv("GROQ_API_KEY")
    if not key and os.path.exists(".env"):
        with open(".env", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("GROQ_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key or key == "your_groq_api_key_here":
        return None
    return key


def load_data(source):
    """Read the CSV and validate it; stop with a clear error if anything is wrong."""
    try:
        df = pd.read_csv(source)
    except pd.errors.EmptyDataError:
        st.error("The file is empty. Please upload a CSV with data.")
        st.stop()
    except Exception as e:
        st.error(f"Could not read the file as CSV: {e}")
        st.stop()
    if df.empty:
        st.error("The file has headers but no rows.")
        st.stop()
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        st.error(f"Missing required column(s): {', '.join(missing)}")
        st.stop()
    return df


def clean_data(df):
    """Coerce types, drop unusable rows and warn about them."""
    df = df[REQUIRED_COLS].copy()
    df["channel"] = df["channel"].astype(str).str.strip()
    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    n_bad_dates = int(df["start_date"].isna().sum())
    if n_bad_dates:
        st.warning(f"{n_bad_dates} row(s) have an unparseable start_date (kept; dates are not used in KPIs).")
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    bad = (df[NUM_COLS].isna().any(axis=1)
           | (df[NUM_COLS] < 0).any(axis=1)
           | df["campaign_id"].isna()
           | df["channel"].isin(["", "nan"]))
    if bad.any():
        st.warning(f"Dropped {int(bad.sum())} row(s) with missing/non-numeric/negative values or missing ID/channel.")
        df = df[~bad]
    if df.empty:
        st.error("No valid rows remain after cleaning.")
        st.stop()
    dup = int(df["campaign_id"].duplicated().sum())
    if dup:
        st.warning(f"{dup} duplicate campaign_id value(s) found.")
    if (df["clicks"] > df["impressions"]).any():
        st.warning("Some rows have clicks greater than impressions; please check the data.")
    return df.reset_index(drop=True)


def safe_div(num, den):
    """Division that gives NaN (shown as N/A) when the denominator is zero."""
    return num / den.where(den > 0)


def add_kpis(df):
    out = df.copy()
    out["ctr_pct"] = safe_div(out["clicks"], out["impressions"]) * 100
    out["conv_rate_pct"] = safe_div(out["conversions"], out["clicks"]) * 100
    out["cost_per_click"] = safe_div(out["spend"], out["clicks"])
    out["cost_per_conversion"] = safe_div(out["spend"], out["conversions"])
    return out


def fmt_display(df):
    """Format KPI columns as text so undefined values show 'N/A'."""
    out = df.copy()
    for c in KPI_COLS:
        out[c] = out[c].map(lambda v: "N/A" if pd.isna(v) else f"{v:,.2f}")
    return out


def to_records(df, cols):
    """Convert a few columns/rows to JSON-safe dicts; NaN becomes 'N/A'."""
    out = df[cols].copy()
    for c in KPI_COLS:
        if c in out.columns:
            out[c] = out[c].round(2)
    recs = json.loads(out.to_json(orient="records"))
    return [{k: ("N/A" if v is None else v) for k, v in r.items()} for r in recs]


def ask_groq(prompt, data_obj):
    """One Groq call, fully wrapped. Returns text or None."""
    content = prompt.replace("{DATA}", json.dumps(data_obj, ensure_ascii=False, indent=1))
    try:
        client = Groq(api_key=API_KEY)
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": content}],
            temperature=0.2,
        )
        text = (resp.choices[0].message.content or "").strip()
    except Exception as e:
        st.error(f"Groq API error: {e}")
        return None
    if not text:
        st.warning("The AI returned an empty response. Please try again.")
        return None
    return text


def strip_fences(text):
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        if t.rstrip().endswith("```"):
            t = t.rstrip()[:-3]
    return t.strip()


def parse_shifts(raw, valid_channels):
    """Parse strict JSON, keep only shifts that use real channel names."""
    try:
        data = json.loads(strip_fences(raw))
    except json.JSONDecodeError:
        st.warning("The AI did not return valid JSON. Please click the button again.")
        return None
    if not isinstance(data, list):
        st.warning("AI output was not a JSON list. Please try again.")
        return None
    good = []
    for item in data:
        if not isinstance(item, dict) or not {"from_channel", "to_channel", "reason"} <= item.keys():
            st.warning("Skipped one item with missing keys.")
            continue
        if item["from_channel"] not in valid_channels or item["to_channel"] not in valid_channels:
            st.warning(f"Rejected a shift with an unknown channel: "
                       f"{item['from_channel']} -> {item['to_channel']}")
            continue
        good.append(item)
    if not good:
        st.warning("No valid budget shifts were returned.")
        return None
    return good


# ---------- Page ----------
st.set_page_config(page_title="Marketing Campaign Performance Reporter", layout="wide")
st.title("Marketing Campaign Performance Reporter")

API_KEY = get_api_key()
if not API_KEY:
    st.error("GROQ_API_KEY is missing. Add it to Streamlit secrets, an environment variable, or a local .env file.")
    st.stop()

# ---------- Upload ----------
st.header("1. Upload data")
use_sample = st.checkbox("Use sample data")
uploaded = st.file_uploader("Upload campaigns.csv", type=["csv"])

if use_sample:
    if not os.path.exists(SAMPLE_PATH):
        st.error(f"{SAMPLE_PATH} not found. Run generate_data.py first.")
        st.stop()
    raw_df = load_data(SAMPLE_PATH)
elif uploaded is not None:
    raw_df = load_data(uploaded)
else:
    st.info("Upload a CSV or tick 'Use sample data' to begin.")
    st.stop()

df = clean_data(raw_df)
st.subheader("Data preview")
st.dataframe(df, use_container_width=True)

# ---------- KPIs ----------
camp = add_kpis(df)
camp_sorted = camp.sort_values("cost_per_conversion", ascending=True, na_position="last").reset_index(drop=True)

st.header("2. Campaign KPIs")
st.markdown("""
**Formulas** (undefined cases show **N/A**, never an invented value):
- CTR % = clicks / impressions x 100
- Conversion rate % = conversions / clicks x 100
- Cost per click = spend / clicks
- Cost per conversion = spend / conversions
""")
st.caption("Sorted by cost per conversion (lowest first); campaigns with N/A are listed last.")
st.dataframe(fmt_display(camp_sorted.assign(start_date=camp_sorted["start_date"].dt.date)),
             use_container_width=True)

n_na = int(camp["cost_per_conversion"].isna().sum())
if n_na:
    st.info(f"{n_na} campaign(s) have N/A cost per conversion (zero conversions) and are excluded from best/worst ranking.")

# Channel level: sum first, then compute ratios (not an average of ratios)
chan = (camp.groupby("channel", as_index=False)[NUM_COLS].sum()
        .merge(camp.groupby("channel").size().rename("campaigns").reset_index(), on="channel"))
chan = add_kpis(chan).sort_values("cost_per_conversion", na_position="last").reset_index(drop=True)

st.header("3. Channel performance")
st.dataframe(fmt_display(chan), use_container_width=True)

c1, c2, c3 = st.columns(3)
for col, metric, title in [(c1, "cost_per_conversion", "Cost per conversion (INR)"),
                           (c2, "ctr_pct", "CTR (%)"),
                           (c3, "conv_rate_pct", "Conversion rate (%)")]:
    with col:
        st.markdown(f"**{title}**")
        series = chan.set_index("channel")[metric].dropna()
        if series.empty:
            st.warning("No defined values to chart.")
        else:
            st.bar_chart(series)
        dropped = chan.loc[chan[metric].isna(), "channel"].tolist()
        if dropped:
            st.caption(f"N/A (not charted): {', '.join(dropped)}")

# ---------- AI ----------
st.header("4. AI report (Groq)")
st.caption("The AI receives only the computed KPI values below and must not recalculate anything.")

valid = camp[camp["cost_per_conversion"].notna()]
cols_needed = ["campaign_id", "channel", "spend", "ctr_pct", "conv_rate_pct",
               "cost_per_click", "cost_per_conversion"]
overall = {
    "total_spend": round(float(camp["spend"].sum()), 2),
    "total_conversions": int(camp["conversions"].sum()),
    "overall_cost_per_conversion": ("N/A" if camp["conversions"].sum() == 0
                                    else round(float(camp["spend"].sum() / camp["conversions"].sum()), 2)),
    "campaigns_total": int(len(camp)),
    "campaigns_with_na_cost_per_conversion": n_na,
}
best = to_records(valid.nsmallest(5, "cost_per_conversion"), cols_needed) if not valid.empty else []
worst = to_records(valid.nlargest(5, "cost_per_conversion"), cols_needed) if not valid.empty else []
chan_recs = to_records(chan, ["channel", "campaigns", "spend", "ctr_pct", "conv_rate_pct",
                              "cost_per_click", "cost_per_conversion"])

for k in ("summary", "shifts", "slides"):
    st.session_state.setdefault(k, None)

b1, b2, b3 = st.columns(3)
if b1.button("Executive summary"):
    if valid.empty:
        st.warning("No campaign has a defined cost per conversion, so there is no best/worst to summarise.")
    else:
        with st.spinner("Writing summary..."):
            st.session_state["summary"] = ask_groq(
                SUMMARY_PROMPT, {"overall": overall, "best_campaigns": best, "worst_campaigns": worst})
if b2.button("Budget shift suggestions"):
    with st.spinner("Analysing channels..."):
        raw = ask_groq(BUDGET_PROMPT, {"overall": overall, "channels": chan_recs})
        if raw:
            st.session_state["shifts"] = parse_shifts(raw, set(chan["channel"]))
if b3.button("5-slide outline"):
    if valid.empty:
        st.warning("No campaign has a defined cost per conversion, so the outline cannot be grounded.")
    else:
        with st.spinner("Building outline..."):
            raw = ask_groq(SLIDES_PROMPT, {"overall": overall, "channels": chan_recs,
                                           "best_campaigns": best[:3], "worst_campaigns": worst[:3]})
            if raw:
                if raw.count("## Slide") != 5:
                    st.warning("The AI did not return exactly 5 slides. Review before use.")
                st.session_state["slides"] = raw

summary, shifts, slides = (st.session_state[k] for k in ("summary", "shifts", "slides"))

if summary:
    st.subheader("Executive summary")
    words = len(summary.split())
    if words > 200:
        st.warning(f"Summary has {words} words (limit 200). Please shorten before use.")
    st.write(summary)
if shifts:
    st.subheader("Budget shift suggestions")
    for s in shifts:
        st.markdown(f"- **{s['from_channel']} -> {s['to_channel']}**: {s['reason']}")
    st.caption("These are suggestions, not guarantees.")
if slides:
    st.subheader("5-slide outline")
    st.markdown(slides)

# ---------- Downloads ----------
if summary or shifts:
    report = "# Marketing Campaign Performance Report\n\n"
    if summary:
        report += "## Executive Summary\n\n" + summary + "\n\n"
    if shifts:
        report += "## Budget Shift Suggestions\n\n"
        report += "\n".join(f"- **{s['from_channel']} -> {s['to_channel']}**: {s['reason']}" for s in shifts)
        report += "\n\n"
    report += f"---\n_{RESPONSIBLE_NOTE}_\n"
    st.download_button("Download report (.md)", report, file_name="campaign_report.md", mime="text/markdown")
if slides:
    st.download_button("Download slide outline (.md)", slides + f"\n\n---\n_{RESPONSIBLE_NOTE}_\n",
                       file_name="slide_outline.md", mime="text/markdown")

# ---------- Footer ----------
st.divider()
st.caption("Responsible AI: " + RESPONSIBLE_NOTE)
