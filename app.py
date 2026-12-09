
import re
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Executive Analytics Capstone",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Executive Analytics Capstone")
st.caption(
    "Customer churn | Five business insights | Recommendations | "
    "Impact scenarios"
)


# ---------- DATA LOADING AND CLEANING ----------

def normalize(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def find_column(df, aliases):
    columns = {normalize(col): col for col in df.columns}

    for alias in aliases:
        if normalize(alias) in columns:
            return columns[normalize(alias)]

    for col in df.columns:
        cleaned = normalize(col)
        for alias in aliases:
            if normalize(alias) in cleaned:
                return col

    return None


uploaded = st.sidebar.file_uploader(
    "Upload customer churn CSV",
    type=["csv"]
)

if uploaded is not None:
    try:
        df = pd.read_csv(uploaded)
    except Exception as exc:
        st.error(f"Unable to read the uploaded CSV: {exc}")
        st.stop()
else:
    try:
        df = pd.read_csv("customer_churn_sample.csv")
    except Exception:
        st.info(
            "Upload your Task-3 customer churn CSV using the sidebar, "
            "or place customer_churn_sample.csv beside app.py."
        )
        st.stop()

df.columns = [str(col).strip() for col in df.columns]

churn_col = find_column(df, ["Churn"])
tenure_col = find_column(df, ["tenure", "monthswithcompany"])
charges_col = find_column(
    df, ["MonthlyCharges", "monthlycharge", "monthlybill"]
)
contract_col = find_column(df, ["Contract", "contracttype"])
payment_col = find_column(df, ["PaymentMethod", "paymenttype"])
support_col = find_column(df, ["TechSupport", "technicalsupport"])
security_col = find_column(df, ["OnlineSecurity"])
customer_id_col = find_column(df, ["customerID", "customerid", "clientid"])

if churn_col is None:
    st.error(
        "A Churn column was not found. Check that you uploaded the "
        "customer churn dataset containing a churn outcome column."
    )
    st.stop()

# Standardize churn labels for analysis.
df[churn_col] = df[churn_col].astype(str).str.strip().str.lower()
churn_map = {
    "yes": 1, "y": 1, "true": 1, "1": 1, "churned": 1,
    "no": 0, "n": 0, "false": 0, "0": 0, "retained": 0
}
df["_churn"] = df[churn_col].map(churn_map)
df = df.dropna(subset=["_churn"]).copy()
df["_churn"] = df["_churn"].astype(int)

if customer_id_col:
    df = df.drop_duplicates(subset=[customer_id_col])

if df.empty:
    st.error("No usable Yes/No churn records were found.")
    st.stop()

if tenure_col:
    df[tenure_col] = pd.to_numeric(df[tenure_col], errors="coerce")

if charges_col:
    df[charges_col] = pd.to_numeric(df[charges_col], errors="coerce")

total_customers = len(df)
churned = int(df["_churn"].sum())
retained = total_customers - churned
churn_rate = df["_churn"].mean() * 100

avg_charges = (
    df[charges_col].median()
    if charges_col and df[charges_col].notna().any()
    else 0
)


# ---------- HELPER FUNCTIONS ----------

def group_churn_rate(column):
    if not column:
        return None

    result = (
        df.groupby(column, dropna=False)["_churn"]
        .agg(["mean", "count"])
        .reset_index()
    )
    result["Churn Rate (%)"] = (result["mean"] * 100).round(1)
    result = result.rename(columns={column: "Group"})
    result["Group"] = result["Group"].astype(str)
    return result[["Group", "count", "Churn Rate (%)"]].sort_values(
        "Churn Rate (%)", ascending=False
    )


def highest_group_text(result, feature_name):
    if result is None or result.empty:
        return (
            f"{feature_name}: unavailable because the required "
            "column was not found."
        )

    high = result.iloc[0]
    return (
        f"{feature_name}: {high['Group']} has a churn rate of "
        f"{high['Churn Rate (%)']:.1f}% "
        f"({int(high['count'])} customers in this group)."
    )


# ---------- SEGMENTATION AND RULE-BASED RISK SCORE ----------

df["_risk_score"] = 0

if tenure_col:
    df.loc[df[tenure_col] <= 6, "_risk_score"] += 30
    df.loc[
        (df[tenure_col] > 6) & (df[tenure_col] <= 12),
        "_risk_score"
    ] += 20

if contract_col:
    df.loc[
        df[contract_col].astype(str).str.lower().str.contains(
            "month-to-month|month to month", regex=True
        ),
        "_risk_score"
    ] += 25

if charges_col and df[charges_col].notna().any():
    median_charge = df[charges_col].median()
    df.loc[df[charges_col] > median_charge, "_risk_score"] += 15

if payment_col:
    df.loc[
        df[payment_col].astype(str).str.lower().str.contains(
            "electronic check", regex=False
        ),
        "_risk_score"
    ] += 15

if support_col:
    df.loc[
        df[support_col].astype(str).str.lower().isin(
            ["no", "no internet service", "false", "0"]
        ),
        "_risk_score"
    ] += 10

if security_col:
    df.loc[
        df[security_col].astype(str).str.lower().isin(
            ["no", "no internet service", "false", "0"]
        ),
        "_risk_score"
    ] += 5

df["_risk_score"] = df["_risk_score"].clip(0, 100)

df["_risk_level"] = pd.cut(
    df["_risk_score"],
    bins=[-1, 29, 59, 100],
    labels=["Low", "Medium", "High"]
)

if tenure_col:
    df["_tenure_segment"] = pd.cut(
        df[tenure_col],
        bins=[-float("inf"), 6, 12, 24, float("inf")],
        labels=["New (0-6 months)", "Early (7-12 months)",
                "Established (13-24 months)", "Loyal (25+ months)"]
    )


# ---------- FIVE EXECUTIVE INSIGHTS ----------

contract_result = group_churn_rate(contract_col)
tenure_result = group_churn_rate("_tenure_segment") if tenure_col else None

if charges_col and df[charges_col].notna().any():
    median_charge = df[charges_col].median()
    df["_charge_group"] = df[charges_col].apply(
        lambda x: "Above median" if pd.notna(x) and x > median_charge
        else "At/below median" if pd.notna(x)
        else "Unknown"
    )
    charges_result = group_churn_rate("_charge_group")
else:
    charges_result = None

risk_result = (
    df.groupby("_risk_level", observed=False)["_churn"]
    .agg(["mean", "count"])
    .reset_index()
)
risk_result["Churn Rate (%)"] = (risk_result["mean"] * 100).round(1)
risk_result["Risk Level"] = risk_result["_risk_level"].astype(str)

insights = [
    (
        "1. Overall churn",
        f"{churned:,} of {total_customers:,} customers churned. "
        f"The observed churn rate is {churn_rate:.1f}%.",
        "Use this as the baseline KPI and track it monthly."
    ),
    (
        "2. Contract type",
        highest_group_text(contract_result, "Contract comparison"),
        "Test suitable retention offers for higher-churn contract groups."
    ),
    (
        "3. Customer tenure",
        highest_group_text(tenure_result, "Tenure comparison"),
        "Review onboarding and early-customer support if newer groups "
        "show higher churn."
    ),
    (
        "4. Monthly charges",
        highest_group_text(charges_result, "Monthly-charge comparison"),
        "Investigate value perception, bill clarity, and plan fit before "
        "changing prices."
    ),
    (
        "5. Churn-risk segments",
        (
            f"The rule-based model assigns {int((df['_risk_level'] == 'High').sum()):,} "
            "customers to High risk, "
            f"{int((df['_risk_level'] == 'Medium').sum()):,} to Medium, and "
            f"{int((df['_risk_level'] == 'Low').sum()):,} to Low risk."
        ),
        "Prioritize a small, measurable retention pilot for high-risk "
        "customers, then compare results with a control group."
    )
]


# ---------- STREAMLIT EXECUTIVE DASHBOARD ----------

st.subheader("Executive snapshot")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Customers analyzed", f"{total_customers:,}")
c2.metric("Customers churned", f"{churned:,}")
c3.metric("Observed churn rate", f"{churn_rate:.1f}%")
c4.metric("Median monthly charges", f"{avg_charges:,.2f}")

st.caption(
    "Figures are calculated from the uploaded dataset after basic "
    "churn-label cleaning and optional duplicate-ID removal."
)

st.subheader("The five insights")

for title, finding, action in insights:
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.write(finding)
        st.write(f"**Recommended action:** {action}")

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    if contract_result is not None and not contract_result.empty:
        st.markdown("**Churn rate by contract**")
        fig = px.bar(
            contract_result,
            x="Group",
            y="Churn Rate (%)",
            text="Churn Rate (%)"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Contract chart unavailable: contract column not found.")

with chart_col2:
    st.markdown("**Observed churn by risk level**")
    risk_chart = risk_result.copy()
    risk_chart = risk_chart[risk_chart["Risk Level"].isin(
        ["Low", "Medium", "High"]
    )]
    if not risk_chart.empty:
        fig = px.bar(
            risk_chart,
            x="Risk Level",
            y="Churn Rate (%)",
            text="Churn Rate (%)"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Risk-level comparison is unavailable.")

st.subheader("Impact scenario — illustrative, not a forecast")

st.write(
    "Assumption: a retention pilot prevents 5%–10% of the customers "
    "who would otherwise churn. Each saved customer stays for three "
    "additional months and pays the dataset's median monthly charge."
)

low_saved = churned * 0.05
high_saved = churned * 0.10
low_revenue = low_saved * avg_charges * 3
high_revenue = high_saved * avg_charges * 3

i1, i2, i3 = st.columns(3)
i1.metric("Illustrative customers retained", f"{low_saved:.1f}–{high_saved:.1f}")
i2.metric(
    "Illustrative 3-month revenue protected",
    f"{low_revenue:,.2f}–{high_revenue:,.2f}"
)
i3.metric("Retention improvement assumption", "5%–10% of churners")

st.warning(
    "This is a scenario calculation, not proven business impact. "
    "It assumes saved customers remain for three months and pay the "
    "median monthly charge. It excludes discounts, operating costs, "
    "profit margin, taxes, and differences in customer value."
)

st.subheader("Limitations")
st.markdown("""
- The dataset may not represent the company's full customer population.
- Historical associations do not prove that a factor causes churn.
- The risk score uses transparent rules, not a trained or calibrated model.
- Risk scores are not probabilities of churn.
- Impact figures are hypothetical and must be validated through a pilot.
- Missing columns can limit some segment comparisons.
- Recommendations should be tested before large-scale deployment.
""")



# ---------- EXECUTIVE PRESENTATION DOWNLOAD ----------

st.divider()
st.subheader("Download your executive presentation outline")

presentation_text = f"""
EXECUTIVE ANALYTICS CAPSTONE
Customer Churn Analysis

SLIDE 1 - EXECUTIVE SUMMARY
Customers analyzed: {total_customers:,}
Customers churned: {churned:,}
Observed churn rate: {churn_rate:.1f}%

SLIDE 2 - OVERALL CHURN
{insights[0][1]}
Recommendation: Track churn regularly.

SLIDE 3 - CONTRACT TYPE
{insights[1][1]}
Recommendation: Test suitable retention offers.

SLIDE 4 - CUSTOMER TENURE
{insights[2][1]}
Recommendation: Improve onboarding if early churn is high.

SLIDE 5 - MONTHLY CHARGES
{insights[3][1]}
Recommendation: Review plan value and affordability.

SLIDE 6 - CHURN-RISK SEGMENTS
{insights[4][1]}
Recommendation: Test a targeted retention pilot.

SLIDE 7 - EXPECTED IMPACT
Illustrative customers retained: {low_saved:.1f} to {high_saved:.1f}
Illustrative 3-month revenue protected:
{low_revenue:,.2f} to {high_revenue:,.2f}

Assumption: 5%-10% of observed churners are retained for
three additional months at the median monthly charge.
This is a hypothetical scenario, not a guaranteed result.

LIMITATIONS
- Historical patterns do not prove causation.
- Risk scores are rule-based, not churn probabilities.
- Impact estimates are hypothetical.
- Validate results through a controlled retention pilot.
"""

st.download_button(
    label="Download Executive Presentation Outline",
    data=presentation_text,
    file_name="Executive_Analytics_Capstone.txt",
    mime="text/plain"
)

st.download_button(
    label="Download Analyzed Customer Data",
    data=df.to_csv(index=False).encode("utf-8"),
    file_name="customer_churn_analysis.csv",
    mime="text/csv"
)


