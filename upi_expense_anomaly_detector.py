import streamlit as st
import pandas as pd

st.set_page_config(page_title="Smart UPI Household Expense Tracker", layout="wide")

CATEGORIES = [
    "Groceries",
    "Utilities",
    "Recharges",
    "Commute",
    "Study & Books",
    "Sudden Large Expense",
]

DEFAULT_EXPENSES = [
    {"name": "Kirana Store", "category": "Groceries", "payment_mode": "UPI", "amount": 2400.0},
    {"name": "Vegetable & Fruit Market", "category": "Groceries", "payment_mode": "UPI", "amount": 1100.0},
    {"name": "Electricity & Water Bill", "category": "Utilities", "payment_mode": "UPI", "amount": 2150.0},
    {"name": "Mobile & Broadband Recharge", "category": "Recharges", "payment_mode": "UPI", "amount": 899.0},
    {"name": "Local Train & Auto Fare", "category": "Commute", "payment_mode": "UPI", "amount": 1650.0},
    {"name": "Textbooks & Notebooks", "category": "Study & Books", "payment_mode": "Cash", "amount": 1200.0},
    {"name": "Emergency Appliance Repair", "category": "Sudden Large Expense", "payment_mode": "UPI", "amount": 5500.0},
]

if "expenses" not in st.session_state:
    st.session_state.expenses = DEFAULT_EXPENSES.copy()

st.title("Smart UPI Household Expense & Budget Tracker")

with st.sidebar:
    st.header("Budget & Alert Rules")
    monthly_budget = st.number_input(
        "Monthly Budget (INR)", min_value=1000.0, value=25000.0, step=500.0
    )

    st.subheader("HIGH_SPIKE_ALERT Logic")
    spike_multiplier = st.slider(
        "Category Average Multiplier", min_value=1.2, max_value=5.0, value=2.0, step=0.1
    )
    budget_share_alert_pct = st.slider(
        "Single Expense % of Monthly Budget Alert", min_value=5.0, max_value=60.0, value=20.0, step=1.0
    )
    safe_cap_buffer = st.slider(
        "Next Month Safe Cap Buffer (%)", min_value=0, max_value=50, value=10, step=5
    )

st.subheader("Add New Expense")
with st.form("add_expense_form", clear_on_submit=True):
    col1, col2, col3, col4 = st.columns([2.5, 2, 1.5, 1.5])
    with col1:
        exp_name = st.text_input("Expense Name / Description", placeholder="e.g., Monthly Ration")
    with col2:
        exp_cat = st.selectbox("Category", CATEGORIES)
    with col3:
        exp_mode = st.selectbox("Payment Mode", ["UPI", "Cash", "Card", "Bank Transfer"])
    with col4:
        exp_amount = st.number_input("Amount (INR)", min_value=0.0, step=50.0)

    submitted = st.form_submit_button("Add Expense")
    if submitted:
        if exp_name.strip() and exp_amount > 0:
            st.session_state.expenses.append(
                {
                    "name": exp_name.strip(),
                    "category": exp_cat,
                    "payment_mode": exp_mode,
                    "amount": float(exp_amount),
                }
            )
            st.success("Expense added!")
        else:
            st.warning("Please enter a valid expense name and amount greater than 0.")

df = pd.DataFrame(st.session_state.expenses)

total_spent = df["amount"].sum() if not df.empty else 0.0
remaining_budget = monthly_budget - total_spent
upi_spent = df[df["payment_mode"] == "UPI"]["amount"].sum() if not df.empty else 0.0
non_upi_spent = total_spent - upi_spent
upi_pct = (upi_spent / total_spent * 100) if total_spent > 0 else 0.0

st.subheader("Overall Calculations")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Spent", f"INR {total_spent:,.2f}")
m2.metric("Remaining Budget", f"INR {remaining_budget:,.2f}")
m3.metric("UPI Total Spent", f"INR {upi_spent:,.2f}", f"{upi_pct:.1f}% of spent")
m4.metric("Other Modes Spent", f"INR {non_upi_spent:,.2f}")

cat_summary_rows = []
for cat in CATEGORIES:
    cat_df = df[df["category"] == cat] if not df.empty else pd.DataFrame()
    cat_total = cat_df["amount"].sum() if not cat_df.empty else 0.0
    cat_avg = cat_df["amount"].mean() if not cat_df.empty else 0.0
    pct_of_budget = (cat_total / monthly_budget * 100) if monthly_budget > 0 else 0.0
    safe_cap = cat_total * (1 + safe_cap_buffer / 100.0)
    spike_threshold = cat_avg * spike_multiplier if cat_avg > 0 else float("inf")
    budget_threshold_amt = monthly_budget * (budget_share_alert_pct / 100.0)

    has_spike = False
    if not cat_df.empty:
        has_spike = bool(
            (cat_df["amount"] > spike_threshold).any()
            or (cat_df["amount"] >= budget_threshold_amt).any()
        )

    cat_summary_rows.append(
        {
            "Category": cat,
            "Total Spent (INR)": round(cat_total, 2),
            "Average Expense (INR)": round(cat_avg, 2),
            "% of Monthly Budget": round(pct_of_budget, 2),
            "Next Month Safe Cap (INR)": round(safe_cap, 2),
            "Status": "HIGH_SPIKE_ALERT" if has_spike else "NORMAL",
        }
    )

cat_summary_df = pd.DataFrame(cat_summary_rows)

if not df.empty:
    avg_map = cat_summary_df.set_index("Category")["Average Expense (INR)"].to_dict()
    budget_threshold_amt = monthly_budget * (budget_share_alert_pct / 100.0)

    def check_expense_alert(row):
        cat_avg_val = avg_map.get(row["category"], 0.0)
        reasons = []
        if cat_avg_val > 0 and row["amount"] > (cat_avg_val * spike_multiplier):
            reasons.append(f">{spike_multiplier}x category avg")
        if row["amount"] >= budget_threshold_amt:
            reasons.append(f">={budget_share_alert_pct}% of budget")
        return f"HIGH_SPIKE_ALERT ({', '.join(reasons)})" if reasons else "OK"

    df_display = df.copy()
    df_display["Alert Status"] = df_display.apply(check_expense_alert, axis=1)
    df_display["% of Monthly Budget"] = (df_display["amount"] / monthly_budget * 100).round(2)
else:
    df_display = pd.DataFrame(
        columns=["name", "category", "payment_mode", "amount", "% of Monthly Budget", "Alert Status"]
    )

st.subheader("Expenses & Anomaly Detection")
st.dataframe(df_display, use_container_width=True)

st.subheader("Category Breakdown & Next Month Safe Cap")
st.dataframe(cat_summary_df, use_container_width=True)

st.subheader("Summary & Safe Cap Report")
alert_categories = cat_summary_df[cat_summary_df["Status"] == "HIGH_SPIKE_ALERT"]["Category"].tolist()
alert_transactions = (
    df_display[df_display["Alert Status"].str.startswith("HIGH_SPIKE_ALERT")]["name"].tolist()
    if not df_display.empty
    else []
)

report_lines = [
    f"- **Monthly Budget:** INR {monthly_budget:,.2f}",
    f"- **Total Spent:** INR {total_spent:,.2f}",
    f"- **Remaining Budget:** INR {remaining_budget:,.2f}",
    f"- **UPI Spent vs Other Spent:** INR {upi_spent:,.2f} vs INR {non_upi_spent:,.2f}",
    f"- **Categories with HIGH_SPIKE_ALERT:** {', '.join(alert_categories) if alert_categories else 'None'}",
    f"- **Transactions with HIGH_SPIKE_ALERT:** {', '.join(alert_transactions) if alert_transactions else 'None'}",
]
st.markdown("\n".join(report_lines))

if st.button("Reset to Sample Data"):
    st.session_state.expenses = DEFAULT_EXPENSES.copy()
    st.rerun()
