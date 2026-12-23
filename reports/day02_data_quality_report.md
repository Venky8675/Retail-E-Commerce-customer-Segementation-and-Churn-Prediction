# Day 2 – Data Quality Assessment Report

## Project
Retail & Ecommerce – Customer Segmentation and Churn Prediction System

## Organization
Axlero

## Objective
Perform comprehensive data quality assessment and establish business rules for transactional data preprocessing.

## Dataset Overview

| Metric | Value |
|---|---:|
| Total transaction lines | 1,067,371 |
| Total columns | 8 |
| Unique customers | 5,942 |
| Unique invoices | 53,628 |
| Unique products | 5,305 |
| Unique countries | 43 |

## Initial Data Quality Findings

- 243,007 records have missing customer identifiers.
- 4,382 records have missing product descriptions.
- 34,335 records were identified as repeated occurrences of exact duplicate rows.
- 22,950 records contain negative quantities.
- 19,494 transaction lines belong to cancelled invoices.
- 6,202 records contain zero prices.
- Five records contain negative prices.

These issue categories may overlap.

## Technical Implementation

- Developed a reusable Python data quality module.
- Implemented schema and data type validation.
- Assessed missing values and duplicate records.
- Investigated candidate primary keys.
- Analyzed cancelled transactions and negative quantities.
- Applied IQR-based outlier detection.
- Defined proposed data preprocessing business rules.
- Generated structured CSV reports and visualizations.

## Business Recommendations

- Exclude unidentified customers from customer-level modeling.
- Retain appropriate unidentified transactions for overall sales analysis.
- Separate returns and cancellations from successful purchases.
- Investigate high-value transactions before removing outliers.
- Use a generated transaction identifier as the PostgreSQL primary key.
- Preserve the original raw dataset.

## Next Steps

Create the PostgreSQL database, define the transaction table schema and prepare the data ingestion pipeline.

## Status

In Progress – Day 2 assessment to be verified against notebook execution.