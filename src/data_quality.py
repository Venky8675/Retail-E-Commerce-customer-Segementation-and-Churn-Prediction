import pandas as pd


# ==========================================
# 1. Dataset Overview
# ==========================================

def dataset_overview(df):

    return pd.DataFrame({
        "Metric": [
            "Total Rows",
            "Total Columns",
            "Duplicate Rows",
            "Memory Usage (MB)"
        ],
        "Value": [
            len(df),
            df.shape[1],
            df.duplicated().sum(),
            round(
                df.memory_usage(deep=True).sum()
                / (1024 ** 2), 2
            )
        ]
    })


# ==========================================
# 2. Missing Value Report
# ==========================================

def missing_value_report(df):

    report = pd.DataFrame({
        "Column": df.columns,
        "Data_Type": df.dtypes.astype(str).values,
        "Total_Records": len(df),
        "Non_Null_Count": df.notna().sum().values,
        "Missing_Count": df.isna().sum().values,
        "Missing_Percentage": (
            df.isna().mean().values * 100
        ).round(2)
    })

    return report.sort_values(
        "Missing_Percentage",
        ascending=False
    ).reset_index(drop=True)


# ==========================================
# 3. Duplicate Report
# ==========================================

def duplicate_report(df):

    duplicate_count = df.duplicated().sum()

    return pd.DataFrame({
        "Total_Records": [len(df)],
        "Duplicate_Count": [duplicate_count],
        "Duplicate_Percentage": [
            round(duplicate_count / len(df) * 100, 2)
        ],
        "Records_After_Deduplication": [
            len(df) - duplicate_count
        ]
    })


# ==========================================
# 4. Unique Value Report
# ==========================================

def unique_value_report(df):

    return pd.DataFrame({
        "Column": df.columns,
        "Unique_Values": df.nunique().values,
        "Missing_Count": df.isna().sum().values
    })


# ==========================================
# 5. Schema Validation
# ==========================================

def validate_schema(df):

    expected_columns = [
        "Invoice",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "Price",
        "Customer ID",
        "Country"
    ]

    report = []

    for column in expected_columns:

        exists = column in df.columns

        report.append({
            "Column": column,
            "Exists": exists,
            "Actual_Data_Type": (
                str(df[column].dtype)
                if exists else "Not Available"
            ),
            "Status": "PASS" if exists else "FAIL"
        })

    return pd.DataFrame(report)


# ==========================================
# 6. Transaction Validation
# ==========================================

def transaction_validation(df):

    invoice = (
        df["Invoice"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    rules = {
        "Missing Customer ID":
            df["Customer ID"].isna(),

        "Missing Description":
            df["Description"].isna(),

        "Duplicate Rows":
            df.duplicated(),

        "Negative Quantity":
            df["Quantity"] < 0,

        "Zero Quantity":
            df["Quantity"] == 0,

        "Negative Price":
            df["Price"] < 0,

        "Zero Price":
            df["Price"] == 0,

        "Cancelled Transaction":
            invoice.str.startswith("C", na=False),

        "Missing Invoice":
            df["Invoice"].isna(),

        "Missing StockCode":
            df["StockCode"].isna(),

        "Missing InvoiceDate":
            df["InvoiceDate"].isna(),

        "Missing Country":
            df["Country"].isna()
    }

    report = []

    for rule, mask in rules.items():

        count = int(mask.sum())

        report.append({
            "Validation_Rule": rule,
            "Issue_Count": count,
            "Issue_Percentage": round(
                count / len(df) * 100, 4
            )
        })

    return pd.DataFrame(report)


# ==========================================
# 7. Outlier Detection Using IQR
# ==========================================

def outlier_report(df, columns):

    report = []

    for column in columns:

        series = df[column].dropna()

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)

        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        outliers = series[
            (series < lower_bound) |
            (series > upper_bound)
        ]

        report.append({
            "Column": column,
            "Q1": q1,
            "Q3": q3,
            "IQR": iqr,
            "Lower_Bound": lower_bound,
            "Upper_Bound": upper_bound,
            "Outlier_Count": len(outliers),
            "Outlier_Percentage": round(
                len(outliers) / len(series) * 100, 2
            )
        })

    return pd.DataFrame(report)