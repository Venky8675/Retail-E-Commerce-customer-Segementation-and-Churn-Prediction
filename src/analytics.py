from pathlib import Path

import pandas as pd
import numpy as np

from sqlalchemy import text
from src.database import get_engine

# =====================================
# 1. PROJECT CONFIGURATION
# =====================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_PATH = PROJECT_ROOT / "reports"

REPORT_PATH.mkdir(
    parents=True,
    exist_ok=True
)

# =====================================
# 2. LOAD DATA FROM POSTGRESQL
# =====================================

def load_analytics_data():

    engine = get_engine()

    try:

        with engine.connect() as conn:

            cleaned_df = pd.read_sql(
                text("""
                    SELECT *
                    FROM cleaned.transactions
                """),
                conn
            )

            customer_df = pd.read_sql(
                text("""
                    SELECT *
                    FROM cleaned.customer_transactions
                """),
                conn
            )

        for df in [cleaned_df, customer_df]:

            df["invoice_date"] = pd.to_datetime(
                df["invoice_date"]
            )

            df["customer_id"] = df[
                "customer_id"
            ].astype("Int64")

            df["invoice"] = df[
                "invoice"
            ].astype("string")

            df["stock_code"] = df[
                "stock_code"
            ].astype("string")

        return cleaned_df, customer_df

    finally:

        engine.dispose()

# =====================================
# 3. BUSINESS KPIs
# =====================================

def calculate_business_kpis(
    cleaned_df,
    customer_df
):

    total_revenue = cleaned_df[
        "total_amount"
    ].sum()

    total_orders = cleaned_df[
        "invoice"
    ].nunique()

    total_customers = customer_df[
        "customer_id"
    ].nunique()

    identified_revenue = customer_df[
        "total_amount"
    ].sum()

    anonymous_revenue = (
        total_revenue - identified_revenue
    )

    customer_orders = (
        customer_df
        .groupby("customer_id")["invoice"]
        .nunique()
    )

    repeat_customers = (
        customer_orders > 1
    ).sum()

    one_time_customers = (
        customer_orders == 1
    ).sum()

    kpis = pd.DataFrame({

        "Metric": [

            "Gross Purchase Revenue",
            "Total Purchase Orders",
            "Total Identified Customers",
            "Total Purchase Lines",
            "Total Units Sold",
            "Unique Products",
            "Unique Countries",
            "Average Order Value",
            "Average Identified Customer Spending",
            "Identified Customer Revenue",
            "Anonymous Customer Revenue",
            "Repeat Customers",
            "One Time Customers",
            "Repeat Purchase Rate (%)"

        ],

        "Value": [

            round(total_revenue, 2),

            total_orders,

            total_customers,

            len(cleaned_df),

            cleaned_df["quantity"].sum(),

            cleaned_df["stock_code"].nunique(),

            cleaned_df["country"].nunique(),

            round(
                total_revenue / total_orders, 2
            ),

            round(
                identified_revenue
                / total_customers, 2
            ),

            round(identified_revenue, 2),

            round(anonymous_revenue, 2),

            repeat_customers,

            one_time_customers,

            round(
                repeat_customers
                / total_customers * 100, 2
            )

        ]

    })

    return kpis

# =====================================
# 4. MONTHLY REVENUE ANALYSIS
# =====================================

def monthly_revenue_analysis(df):

    df = df.copy()

    df["month_period"] = (
        df["invoice_date"]
        .dt.to_period("M")
    )

    monthly = (

        df.groupby(
            "month_period",
            as_index=False
        )

        .agg(

            Revenue=("total_amount", "sum"),

            Orders=("invoice", "nunique"),

            Customers=("customer_id", "nunique"),

            Units_Sold=("quantity", "sum"),

            Transaction_Lines=("invoice", "size")

        )

        .sort_values("month_period")

    )

    monthly["Average_Order_Value"] = (

        monthly["Revenue"]
        / monthly["Orders"]

    )

    monthly["Revenue_Growth_Percentage"] = (

        monthly["Revenue"]
        .pct_change(fill_method=None)
        * 100

    )

    monthly["Month"] = monthly[
        "month_period"
    ].astype(str)

    monthly = monthly.drop(
        columns="month_period"
    )

    return monthly.round(2)

# =====================================
# 5. CUSTOMER ANALYSIS
# =====================================

def customer_analysis(df):

    customers = (

        df.groupby(
            "customer_id",
            as_index=False
        )

        .agg(

            Total_Revenue=("total_amount", "sum"),

            Total_Orders=("invoice", "nunique"),

            Total_Units=("quantity", "sum"),

            Unique_Products=("stock_code", "nunique"),

            First_Purchase=("invoice_date", "min"),

            Last_Purchase=("invoice_date", "max")

        )

    )

    customers["Average_Order_Value"] = (

        customers["Total_Revenue"]
        / customers["Total_Orders"]

    )

    customers["Customer_Lifespan_Days"] = (

        customers["Last_Purchase"]
        - customers["First_Purchase"]

    ).dt.days

    customers["Customer_Type"] = np.where(

        customers["Total_Orders"] > 1,

        "Repeat Customer",

        "One Time Customer"

    )

    customers = customers.sort_values(

        "Total_Revenue",

        ascending=False

    ).reset_index(drop=True)

    return customers.round(2)

# =====================================
# 6. PRODUCT ANALYSIS
# =====================================

def product_analysis(df):

    products = (

        df.groupby(
            "stock_code",
            as_index=False
        )

        .agg(

            Revenue=("total_amount", "sum"),

            Units_Sold=("quantity", "sum"),

            Orders=("invoice", "nunique"),

            Customers=("customer_id", "nunique")

        )

    )

    # Use most frequent known description
    # as a display label only.

    descriptions = (

        df.loc[
            ~df["description_missing"].fillna(True),
            ["stock_code", "description"]
        ]

        .dropna()

        .groupby(
            ["stock_code", "description"]
        )

        .size()

        .reset_index(name="Count")

        .sort_values(
            ["stock_code", "Count", "description"],
            ascending=[True, False, True]
        )

        .drop_duplicates("stock_code")

    )

    products = products.merge(

        descriptions[
            ["stock_code", "description"]
        ],

        on="stock_code",

        how="left"

    )

    products["description"] = (
        products["description"]
        .fillna("Unknown Product")
    )

    return products.sort_values(

        "Revenue",

        ascending=False

    ).reset_index(drop=True).round(2)

# =====================================
# 7. COUNTRY ANALYSIS
# =====================================

def country_analysis(df):

    countries = (

        df.groupby(
            "country",
            as_index=False,
            dropna=False
        )

        .agg(

            Revenue=("total_amount", "sum"),

            Orders=("invoice", "nunique"),

            Customers=("customer_id", "nunique"),

            Units_Sold=("quantity", "sum"),

            Transaction_Lines=("invoice", "size")

        )

    )

    countries["Revenue_Percentage"] = (

        countries["Revenue"]

        / countries["Revenue"].sum()

        * 100

    )

    return countries.sort_values(

        "Revenue",

        ascending=False

    ).reset_index(drop=True).round(2)

# =====================================
# 8. COHORT RETENTION ANALYSIS
# =====================================

def cohort_analysis(customer_df):

    df = customer_df[
        ["customer_id", "invoice_date"]
    ].copy()

    df["Order_Month"] = (

        df["invoice_date"]
        .dt.to_period("M")

    )

    df["Cohort_Month"] = (

        df.groupby("customer_id")["Order_Month"]
        .transform("min")

    )

    df["Cohort_Index"] = (

        (
            df["Order_Month"].dt.year
            - df["Cohort_Month"].dt.year
        ) * 12

        + df["Order_Month"].dt.month

        - df["Cohort_Month"].dt.month

    )

    cohort_data = (

        df.groupby(
            ["Cohort_Month", "Cohort_Index"]
        )["customer_id"]

        .nunique()

        .reset_index()

    )

    cohort_counts = cohort_data.pivot(

        index="Cohort_Month",

        columns="Cohort_Index",

        values="customer_id"

    )

    cohort_sizes = cohort_counts[0]

    retention = cohort_counts.div(

        cohort_sizes,

        axis=0

    ) * 100

    # Zero for observed months with no purchases.
    # NaN for months beyond the observation period.

    last_month = df["Order_Month"].max()

    for cohort_month in retention.index:

        for age in retention.columns:

            if cohort_month + int(age) <= last_month:

                if pd.isna(
                    retention.loc[cohort_month, age]
                ):

                    retention.loc[
                        cohort_month, age
                    ] = 0.0

    retention.index = retention.index.astype(str)

    return retention.round(2)

# =====================================
# 9. PARETO ANALYSIS
# =====================================

def pareto_analysis(customers):

    pareto = customers.sort_values(

        "Total_Revenue",

        ascending=False

    ).reset_index(drop=True).copy()

    pareto["Customer_Rank"] = np.arange(

        1,

        len(pareto) + 1

    )

    pareto["Cumulative_Revenue"] = (

        pareto["Total_Revenue"].cumsum()

    )

    pareto["Cumulative_Revenue_Percentage"] = (

        pareto["Cumulative_Revenue"]

        / pareto["Total_Revenue"].sum()

        * 100

    )

    pareto["Cumulative_Customer_Percentage"] = (

        pareto["Customer_Rank"]

        / len(pareto)

        * 100

    )

    return pareto

# =====================================
# 10. MAIN ANALYTICS PIPELINE
# =====================================

def run_analytics():

    print("Loading cleaned PostgreSQL data...")

    cleaned_df, customer_df = (
        load_analytics_data()
    )

    assert len(cleaned_df) == 1007913

    assert len(customer_df) == 779425

    assert customer_df[
        "customer_id"
    ].nunique() == 5878

    assert np.isclose(

        cleaned_df["total_amount"].sum(),

        20476260.45,

        rtol=0,

        atol=0.01

    )

    kpis = calculate_business_kpis(
        cleaned_df,
        customer_df
    )

    monthly = monthly_revenue_analysis(
        cleaned_df
    )

    customers = customer_analysis(
        customer_df
    )

    products = product_analysis(
        cleaned_df
    )

    countries = country_analysis(
        cleaned_df
    )

    cohort = cohort_analysis(
        customer_df
    )

    pareto = pareto_analysis(
        customers
    )

    reports = {

        "business_kpis": kpis,

        "monthly_revenue": monthly,

        "customer_analysis": customers,

        "product_analysis": products,

        "country_analysis": countries,

        "cohort_analysis": cohort,

        "pareto_analysis": pareto

    }

    for name, report in reports.items():

        report.to_csv(

            REPORT_PATH / f"day06_{name}.csv",

            index=(name == "cohort_analysis")

        )

        print(f"Generated day06_{name}.csv")

    print("\nBUSINESS KPIs\n")

    print(kpis.to_string(index=False))

    print("\nDay 6 analytics completed successfully")

    return reports

if __name__ == "__main__":

    run_analytics()