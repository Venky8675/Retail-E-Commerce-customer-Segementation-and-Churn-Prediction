from pathlib import Path
import pandas as pd

PROJECT_ROOT=Path(__file__).resolve().parents[1]

RAW_DATA_PATH=(
    PROJECT_ROOT /"data"/"raw"/"online_retail_II.xlsx"
)

def load_retail_data(file_path=RAW_DATA_PATH):
    """Load ll worksheets from the Online retail II Excel workbook"""
    file_path=Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    sheets=pd.read_excel(
        file_path,
        sheet_name=None,
        engine="openpyxl"
    )

    print("Available worksheets:")
    for sheet_name,sheet_data in sheets.items():
        print(f"{sheet_name}: {len(sheet_data):,}rows")

    df=pd.concat(
        sheets.values(),
        ignore_index=True
    )

    print("\nDataset loaded Successfully!")
    print(f"Total rows: {df.shape[0]:,}")
    print(f"Total columns: {df.shape[1]}")
    return df
if __name__ =="__main__":
    df=load_retail_data()
    print(df.head())
