import pandas as pd
import numpy as np
import urllib
import urllib.parse
import glob
import os
import re
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.types import NVARCHAR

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


# ---------------------------------------
# 1. Read the FORMAT Excel file
# ---------------------------------------
format_file = "DELHIVERY/format.xlsx" ## add your format path 

format_df = pd.read_excel(format_file)

# Column names/order from format file
columns = list(format_df.columns)

print("Required columns:")
print(columns)

# ---------------------------------------
# 2. Find ALL Excel files inside data folder
# ---------------------------------------
data_files = glob.glob("DELHIVERY/Vendor data/*.xlsx") # vendoe data location 

print("\nData files found:")
for file in data_files:
    print(file)


# ---------------------------------------
# 3. Read and process all data files
# ---------------------------------------
all_data = []

for file in data_files:

    print("\nProcessing:", file)

    df = pd.read_excel(file)

    print("Columns in this file:")
    print(list(df.columns))

    # Add missing columns with 0
    for col in columns:
        if col not in df.columns:
            df[col] = 0

    # Keep only format columns
    # and arrange them in the format order
    df = df[columns]

    all_data.append(df)


# ---------------------------------------
# 4. Combine FORMAT + ALL DATA
# ---------------------------------------
output_df = pd.concat(
    [format_df] + all_data,
    ignore_index=True
)

##########################################
# 4 Origin Center ##
########################################
TARGET_COL = "Origin Center"
NEW_COL = "Origin"
RESULT_COL = "Org"

# Complete lookup dictionary from your provided list
zone_lookup = {
    "Delhi": "North One",
    "Uttar Pradesh": "North One",
    "Haryana": "North One",
    "Rajasthan": "North One",
    "Chandigarh": "North Two",
    "Punjab": "North Two",
    "Himachal Pradesh": "North Two",
    "Uttarakhand": "North Two",
    "Jammu & Kashmir": "North Two",
    "Ladakh": "North Two",
    "West Bengal": "East",
    "Orissa": "East",
    "Bihar": "East",
    "Jharkhand": "East",
    "Assam": "NE (North East)",
    "Meghalaya": "NE (North East)",
    "Tripura": "NE (North East)",
    "Arunachal Pradesh": "NE (North East)",
    "Mizoram": "NE (North East)",
    "Manipur": "NE (North East)",
    "Nagaland": "NE (North East)",
    "Sikkim": "NE (North East)",
    "Gujarat": "West One",
    "Daman & Diu": "West One",
    "Dadra & Nagar Haveli": "West One",
    "Maharashtra": "West Two",
    "Goa": "West Two",
    "Andhra Pradesh": "South One",
    "Telangana": "South One",
    "Karnataka": "South One",
    "Tamil Nadu": "South One",
    "Puducherry": "South One",
    "Kerala": "South Two",
    "Madhya Pradesh": "Central",
    "Chhattisgarh": "Central"
}

if TARGET_COL in output_df.columns:
    # 1. Find the column index position of 'Origin Center' to keep placement clean
    idx = output_df.columns.get_loc(TARGET_COL) + 1
    
    # 2. Extract clean text from inside the parentheses
    extracted_text = output_df[TARGET_COL].astype(str).str.split("(").str[1].str.replace(")", "", regex=False)
    
    # 3. Insert the 'Origin' column right after 'Origin Center'
    output_df.insert(idx, NEW_COL, extracted_text)
    
    # 4. Strip stray whitespace and map to lookup table to fill 'Org'
    mapped_zones = output_df[NEW_COL].str.strip().map(zone_lookup)
    
    # 5. Insert the 'Org' column right after 'Origin'
    output_df.insert(idx + 1, RESULT_COL, mapped_zones)

else:
    print(f"\n[WARNING]: Could not find column '{TARGET_COL}' in the DataFrame!")
    print(f"Available columns are: {list(output_df.columns)}")


##########################################
# 5 Destination Center ##
########################################
TARGET_COL = "Destination Center"
NEW_COL = "Destination"
RESULT_COL = "Destn"

if TARGET_COL in output_df.columns:
    # 1. Find the column index position of 'Origin Center' to keep placement clean
    idx = output_df.columns.get_loc(TARGET_COL) + 1
    
    # 2. Extract clean text from inside the parentheses
    extracted_text = output_df[TARGET_COL].astype(str).str.split("(").str[1].str.replace(")", "", regex=False)
    
    # 3. Insert the 'Origin' column right after 'Origin Center'
    output_df.insert(idx, NEW_COL, extracted_text)
    
    # 4. Strip stray whitespace and map to lookup table to fill 'Org'
    mapped_zones = output_df[NEW_COL].str.strip().map(zone_lookup)
    
    # 5. Insert the 'Org' column right after 'Origin'
    output_df.insert(idx + 1, RESULT_COL, mapped_zones)

else:
    print(f"\n[WARNING]: Could not find column '{TARGET_COL}' in the DataFrame!")
    print(f"Available columns are: {list(output_df.columns)}")

########################################################
# 4. Define the complete TAT Matrix reference data
########################################################

ORIGIN_ZONE_COL = "Org"
DEST_ZONE_COL = "Destn"

# 1. Define the complete TAT Matrix reference data
zones = ['North One', 'North Two', 'East', 'NE (North East)', 'West One', 'West Two', 'South One', 'South Two', 'Central']
matrix_data = [ # North One,  # North Two,  # East,  # NE (North East),  # West One,  # West Two,  # South One,  # South Two
    [4, 4, 5, 5, 4, 4, 4, 4, 3]   # Central
]
df_matrix = pd.DataFrame(matrix_data, index=zones, columns=zones)

# FIX: Clean header names by stripping out hidden spaces
output_df.columns = output_df.columns.astype(str).str.strip()

# FIX: Dynamically find your columns if they aren't named exactly ORIGIN_ZONE_COL and DEST_ZONE_COL
col1_name = ORIGIN_ZONE_COL if ORIGIN_ZONE_COL in output_df.columns else output_df.columns[0]
col2_name = DEST_ZONE_COL if DEST_ZONE_COL in output_df.columns else output_df.columns[1]

print(f"Using columns: '{col1_name}' for rows and '{col2_name}' for columns.")

# FIX: Clean up the data inside the columns to match matrix names perfectly
output_df[col1_name] = output_df[col1_name].astype(str).str.strip()
output_df[col2_name] = output_df[col2_name].astype(str).str.strip()

# 3. Perform the full 2D index lookup
row_idx = df_matrix.index.get_indexer(output_df[col1_name])
col_idx = df_matrix.columns.get_indexer(output_df[col2_name])

# Mask to handle unmatched rows safely
valid_mask = (row_idx != -1) & (col_idx != -1)

# Map values to a new column
output_df['TAT_Answer'] = np.nan
output_df.loc[valid_mask, 'TAT_Answer'] = df_matrix.values[row_idx[valid_mask], col_idx[valid_mask]]


# ########################################################
# # 1. Define the complete Rate Matrix reference data
# ########################################################
# ORIGIN_ZONE_COL = "Org"
# DEST_ZONE_COL = "Destn"

# # 1. Define the updated Matrix reference data from your new image
# ##zones = ['N1', 'N2', 'E', 'NE', 'W1', 'W2', 'S1', 'S2', 'Central']
# zones = ['North One', 'North Two', 'East', 'NE (North East)', 'West One', 'West Two', 'South One', 'South Two', 'Central']
# matrix_data = [
#     [6.24, 6.46, 11.51, 18.4, 9.73, 11.14, 12.0, 17.41, 9.73],   # North One
#     [6.61, 6.35, 12.99, 19.8, 10.8, 11.11, 15.63, 19.41, 11.28], # North Two
#     [10.8, 10.8, 6.7, 14.97, 10.8, 10.8, 11.53, 10.83, 9.73],    # East
#     [10.8, 10.8, 9.73, 8.36, 10.8, 10.8, 10.85, 18.46, 10.8],    # NE (North East)
#     [9.73, 10.8, 13.88, 19.2, 8.3, 6.88, 11.57, 15.42, 10.47],   # West One
#     [11.24, 12.31, 11.0, 19.96, 6.85, 6.24, 10.03, 11.95, 9.73], # West Two
#     [10.8, 11.09, 10.4, 16.88, 10.8, 9.73, 6.28, 9.73, 9.73],    # South One
#     [10.8, 12.32, 11.36, 18.0, 10.8, 10.8, 6.24, 8.3, 10.3],     # South Two
#     [9.73, 10.8, 12.33, 17.5, 6.24, 9.73, 11.17, 13.48, 6.78]    # Central
# ]
# df_matrix = pd.DataFrame(matrix_data, index=zones, columns=zones)

# # Clean up header names to remove unexpected spaces
# df.columns = df.columns.astype(str).str.strip()

# # Dynamically locate your column keys if they differ slightly from 'Column_1'
# col1_name = 'Column_1' if 'Column_1' in df.columns else df.columns[0]
# col2_name = 'Column_2' if 'Column_2' in df.columns else df.columns[1]

# # Clean up row-level values inside your dataset
# df[col1_name] = df[col1_name].astype(str).str.strip()
# df[col2_name] = df[col2_name].astype(str).str.strip()

# # 3. Vectorized Multi-Row Index Matrix Mapping
# row_idx = df_matrix.index.get_indexer(df[col1_name])
# col_idx = df_matrix.columns.get_indexer(df[col2_name])

# # Mask out missing keys to prevent lookups from crashing
# valid_mask = (row_idx != -1) & (col_idx != -1)

# # Assign mapped outputs
# df['TAT_Answer'] = np.nan
# df.loc[valid_mask, 'TAT_Answer'] = df_matrix.values[row_idx[valid_mask], col_idx[valid_mask]]


# ---------------------------------------
# 5. Save output
# ---------------------------------------
save_location = r"DELHIVERY/Transformation data" ## as requirement you change the Save location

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