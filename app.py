import math
from datetime import date
from typing import Tuple

import numpy as np
import pandas as pd
import streamlit as st


st.set_page_config(page_title="Mortgage Calculator",
                   page_icon="🏠", layout="wide")


def compute_monthly_principal_and_interest(loan_amount: float, annual_rate_pct: float, years: int) -> float:
    months = years * 12
    if months <= 0:
        return 0.0
    monthly_rate = (annual_rate_pct / 100.0) / 12.0
    if monthly_rate == 0:
        return loan_amount / months
    factor = (1 + monthly_rate) ** months
    payment = loan_amount * monthly_rate * factor / (factor - 1)
    return payment


def build_amortization_schedule(
    loan_amount: float,
    annual_rate_pct: float,
    years: int,
    extra_principal: float,
    home_price: float,
    annual_pmi_rate_pct: float,
    monthly_property_tax: float,
    monthly_insurance: float,
    monthly_hoa: float,
) -> pd.DataFrame:
    principal_and_interest = compute_monthly_principal_and_interest(
        loan_amount, annual_rate_pct, years)
    monthly_rate = (annual_rate_pct / 100.0) / 12.0
    target_balance_for_pmi_drop = 0.80 * home_price if home_price > 0 else 0.0

    rows = []
    balance = loan_amount
    month = 0

    # Safety guard against infinite loops
    max_months = years * 12 + 600

    while balance > 0.01 and month < max_months:
        month += 1

        interest = balance * monthly_rate
        scheduled_principal = principal_and_interest - \
            interest if principal_and_interest > 0 else 0.0
        if scheduled_principal < 0:
            scheduled_principal = 0.0

        payment_toward_principal = scheduled_principal + \
            max(0.0, extra_principal)
        if payment_toward_principal > balance:
            payment_toward_principal = balance

        new_balance = balance - payment_toward_principal

        # PMI applies if balance/home_price > 80% and a PMI rate is provided
        pmi = 0.0
        if annual_pmi_rate_pct > 0 and home_price > 0 and balance > target_balance_for_pmi_drop:
            pmi = (annual_pmi_rate_pct / 100.0) * balance / 12.0

        total_payment = principal_and_interest + \
            max(0.0, extra_principal) + pmi + \
            monthly_property_tax + monthly_insurance + monthly_hoa

        rows.append(
            {
                "month": month,
                "payment_principal_interest": round(principal_and_interest, 2),
                "interest": round(interest, 2),
                "principal": round(scheduled_principal, 2),
                "extra_principal": round(max(0.0, extra_principal), 2),
                "pmi": round(pmi, 2),
                "property_tax": round(monthly_property_tax, 2),
                "insurance": round(monthly_insurance, 2),
                "hoa": round(monthly_hoa, 2),
                "total_payment": round(total_payment, 2),
                "ending_balance": round(new_balance, 2),
            }
        )

        balance = new_balance

        # Early stop if fully paid
        if balance <= 0.01:
            break

    df = pd.DataFrame(rows)
    if not df.empty:
        df["cumulative_interest"] = df["interest"].cumsum().round(2)
        df["cumulative_principal"] = (
            df["principal"] + df["extra_principal"]).cumsum().round(2)
    return df


def format_currency(amount: float) -> str:
    return f"${amount:,.2f}"


st.title("🏠 Mortgage Payment Calculator")
st.caption("Estimate monthly payments, amortization, and total interest with optional taxes, insurance, HOA, and PMI.")

with st.sidebar:
    st.header("Inputs")

    col_price, col_dp_mode = st.columns([2, 1])
    with col_price:
        home_price = st.number_input(
            "Home price", min_value=0.0, value=450_000.0, step=1_000.0, format="%.2f")
    with col_dp_mode:
        dp_mode = st.selectbox("Down payment mode", ["% of price", "$ amount"])

    if dp_mode == "% of price":
        down_payment_pct = st.number_input(
            "Down payment (%)", min_value=0.0, max_value=100.0, value=20.0, step=0.5, format="%.2f")
        down_payment_amount = home_price * (down_payment_pct / 100.0)
    else:
        down_payment_amount = st.number_input(
            "Down payment ($)", min_value=0.0, value=90_000.0, step=1_000.0, format="%.2f")
        down_payment_pct = (down_payment_amount /
                            home_price * 100.0) if home_price > 0 else 0.0

    loan_amount = max(0.0, home_price - down_payment_amount)

    col_rate, col_term = st.columns(2)
    with col_rate:
        annual_rate_pct = st.number_input(
            "Interest rate (APR %)", min_value=0.0, max_value=100.0, value=6.5, step=0.05, format="%.2f")
    with col_term:
        years = st.slider("Loan term (years)", min_value=5,
                          max_value=40, value=30, step=1)

    st.divider()
    st.subheader("Monthly add-ons")

    col_tax, col_ins, col_hoa = st.columns(3)
    with col_tax:
        tax_mode = st.selectbox("Property tax input", [
                                "% of price (annual)", "$ per month"])
        if tax_mode == "% of price (annual)":
            property_tax_rate_pct = st.number_input(
                "Property tax rate (annual %)", min_value=0.0, max_value=10.0, value=1.2, step=0.1, format="%.2f")
            monthly_property_tax = (
                property_tax_rate_pct / 100.0) * home_price / 12.0
        else:
            monthly_property_tax = st.number_input(
                "Property tax ($/mo)", min_value=0.0, value=300.0, step=10.0, format="%.2f")
    with col_ins:
        monthly_insurance = st.number_input(
            "Homeowners insurance ($/mo)", min_value=0.0, value=120.0, step=10.0, format="%.2f")
    with col_hoa:
        monthly_hoa = st.number_input(
            "HOA dues ($/mo)", min_value=0.0, value=0.0, step=10.0, format="%.2f")

    st.divider()
    st.subheader("Options")

    extra_principal = st.number_input(
        "Extra principal payment ($/mo)", min_value=0.0, value=0.0, step=50.0, format="%.2f")
    default_pmi_rate = 0.5 if down_payment_pct < 20.0 else 0.0
    annual_pmi_rate_pct = st.number_input("PMI rate (annual %, used until 80% LTV)",
                                          min_value=0.0, max_value=5.0, value=default_pmi_rate, step=0.05, format="%.2f")

    st.caption(
        "PMI automatically stops when remaining balance reaches 80% loan-to-value based on the original price.")


principal_and_interest = compute_monthly_principal_and_interest(
    loan_amount, annual_rate_pct, years)

schedule = build_amortization_schedule(
    loan_amount=loan_amount,
    annual_rate_pct=annual_rate_pct,
    years=years,
    extra_principal=extra_principal,
    home_price=home_price,
    annual_pmi_rate_pct=annual_pmi_rate_pct,
    monthly_property_tax=monthly_property_tax,
    monthly_insurance=monthly_insurance,
    monthly_hoa=monthly_hoa,
)

initial_pmi = 0.0
if not schedule.empty:
    initial_pmi = float(schedule.loc[0, "pmi"]
                        ) if schedule.shape[0] > 0 else 0.0

initial_total_monthly = principal_and_interest + extra_principal + \
    monthly_property_tax + monthly_insurance + monthly_hoa + initial_pmi

col_a, col_b, col_c, col_d = st.columns(4)
with col_a:
    st.metric("Loan amount", format_currency(loan_amount))
with col_b:
    st.metric("Monthly P&I", format_currency(principal_and_interest))
with col_c:
    st.metric("Initial total monthly", format_currency(initial_total_monthly))
with col_d:
    if not schedule.empty:
        total_interest = float(schedule["interest"].sum())
    else:
        total_interest = 0.0
    st.metric("Total interest (over schedule)",
              format_currency(total_interest))

st.divider()

tab_chart, tab_table, tab_info = st.tabs(
    ["Charts", "Amortization Table", "Notes"])

with tab_chart:
    if schedule.empty:
        st.info("Enter inputs to generate a schedule.")
    else:
        chart_df = schedule[["month", "ending_balance"]].set_index("month")
        st.subheader("Remaining balance over time")
        st.line_chart(chart_df)

        st.subheader("Payment breakdown (first 24 months)")
        show_n = min(24, len(schedule))
        st.area_chart(
            schedule.head(show_n)[["interest", "principal", "extra_principal", "pmi",
                                   "property_tax", "insurance", "hoa"]].set_index(schedule.head(show_n)["month"])
        )

with tab_table:
    if schedule.empty:
        st.info("No schedule to show yet.")
    else:
        st.dataframe(schedule, width="stretch", height=480)
        csv = schedule.to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV", data=csv,
                           file_name="amortization_schedule.csv", mime="text/csv")
        st.divider()
        st.subheader("Plot selected columns")
        numeric_columns = [c for c in schedule.columns if pd.api.types.is_numeric_dtype(
            schedule[c]) and c != "month"]
        selected_columns = st.multiselect(
            "Columns", options=numeric_columns, default=["ending_balance"])
        chart_type = st.radio("Chart type", options=[
                              "Line", "Area", "Bar"], horizontal=True, index=0)
        if selected_columns:
            plot_df = schedule.set_index("month")[selected_columns]
            if chart_type == "Line":
                st.line_chart(plot_df)
            elif chart_type == "Area":
                st.area_chart(plot_df)
            else:
                st.bar_chart(plot_df)

with tab_info:
    st.markdown(
        """
        ### What this calculator does
        - Estimates payments and amortization for fixed‑rate mortgages.
        - Includes PMI until the remaining balance reaches 80% LTV (based on the original price).

        ### Assumptions and notes
        - Property taxes, insurance, and HOA are entered as flat monthly amounts (or tax rate converted to monthly).
        - Extra principal reduces the balance faster, shortens the term, and lowers total interest.
        - Results are illustrative and not financial advice.

        ### Acronyms used
        - APR: Annual Percentage Rate — yearly interest rate including lender costs, expressed as a percentage.
        - P&I: Principal and Interest — base mortgage payment before taxes, insurance, HOA, or PMI.
        - PMI: Private Mortgage Insurance — typically required when down payment < 20%; charged until 80% LTV.
        - HOA: Homeowners Association — monthly dues for shared community services and amenities (if applicable).
        - LTV: Loan‑to‑Value — loan balance divided by the home's purchase price.
        """
    )
