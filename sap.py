import pandas as pd
import urllib
import urllib.parse
import glob
import os
import re
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.types import NVARCHAR


save_location = r"C:\Users\Suddhant Gautam\OneDrive\Desktop\validation\AGARWAL PACKERS & MOVERS LTD\24-09-2026" ## as requirement you change the Save location

# ============================================================
# SQL Server Details & Database Connection
# ============================================================
server = r"suddhant\MSSQL"
database = "carrier"

params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={server};"
    f"DATABASE={database};"
    f"Trusted_Connection=yes;"
)

# Initialize the SQL execution engine
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
table_name = "Sap_data"


output_df = pd.read_excel(r"C:\Users\Suddhant Gautam\OneDrive\Desktop\validation\AGARWAL PACKERS & MOVERS LTD\24-09-2026\Book14.xlsx")  # Load your format file into a DataFrame

NEW_COL = "GC NO "  # Define the new column name that will be used for matching
# ---------------------------------------
# 6. Fetch Database Details (WITH FALLBACK MATCHING)
# ---------------------------------------
if NEW_COL in output_df.columns:
    print("\nConnecting to SQL Server and fetching matching rows...")

    # A. Pull necessary columns from your SQL Database table (Using Inv.Doc.no. as well)
    sql_query = f"""
        SELECT [LR No], [Inv.Doc.no.], [Sold Name], [Ship Name], [Ship City], [Comp co] ,[SAL_STK_MAT] ,[Cost Center]
        FROM {table_name}
    """
    db_df = pd.read_sql(sql_query, con=engine)

    # Clean text whitespace across matching key columns to ensure absolute alignment
    db_df["LR No"] = db_df["LR No"].astype(str).str.strip()
    db_df["Inv.Doc.no."] = db_df["Inv.Doc.no."].astype(str).str.strip()

    output_df[NEW_COL] = output_df[NEW_COL].astype(str).str.strip()
    output_df["REFERENCE NO"] = (
        output_df["REFERENCE NO"].astype(str).str.strip()
    )  # Ensure this column name matches your format file

    # ----------------------------------------------------
    # STRATEGY: Merge twice independently, then overlay fallback data
    # ----------------------------------------------------

    # Match 1: Primary lookup using the local 'LR' column matched to '[LR No]' in database
    merge_lr = pd.merge(
        output_df[[NEW_COL]],
        db_df,
        left_on=NEW_COL,
        right_on="LR No",
        how="left",
    )

    # Match 2: Fallback lookup using local 'REFERENCE NO' column matched to '[Inv.Doc.no.]' in database
    merge_inv = pd.merge(
        output_df[["REFERENCE NO"]],
        db_df,
        left_on="REFERENCE NO",
        right_on="Inv.Doc.no.",
        how="left",
    )

    # Combine both matches: fill missing values in merge_lr using values from merge_inv
    final_db_data = merge_lr.combine_first(merge_inv)

    # B. Assign the final fallback-resolved columns back to your main DataFrame
    sql_cols = ["Inv.Doc.no.", "Sold Name", "Ship Name", "Ship City", "Comp co", "SAL_STK_MAT", "Cost Center"]
    for col in sql_cols:
        output_df[col] = final_db_data[col]

    # C. Position the 4 new columns right after the local 'LR' column
    current_cols = list(output_df.columns)

    # Remove target SQL columns from their default layout placements
    for c in sql_cols:
        if c in current_cols:
            current_cols.remove(c)

    # Pin them systematically directly down right after our local LR column index location
    lr_idx = current_cols.index(NEW_COL) + 1
    ordered_cols = current_cols[:lr_idx] + sql_cols + current_cols[lr_idx:]
    output_df = output_df[ordered_cols]


# ---------------------------------------
# 5. Save output
# ---------------------------------------
timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
output_file = os.path.join(save_location, f"{timestamp}_output.xlsx")

##--------------------------------------
# timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
# output_file = f"{timestamp}_output.xlsx"
##----------------------------------------

##output_file = "output.xlsx"

output_df.to_excel(
    output_file,
    index=False
)

print("\n===================================")
print("DONE!")
print("Total rows:", len(output_df))
print("Output:", output_file)
print("===================================")
print("*"*240)