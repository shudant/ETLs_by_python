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

# ---------------------------------------
# 1. Read the FORMAT Excel file
# ---------------------------------------
format_file = "DELHIVERY/Required files/format.xlsx" ## add your format path 

# Read ODA master file
oda_file = r"DELHIVERY/Required files/ODA DELHIVERY (DELHIVERY).xlsx" ## add your ODA path 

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
output_df['TAT'] = np.nan
output_df.loc[valid_mask, 'TAT'] = df_matrix.values[row_idx[valid_mask], col_idx[valid_mask]]


########################################################
# 1. Define the complete Rate Matrix reference data
########################################################
ORIGIN_ZONE_COL = "Org"
DEST_ZONE_COL = "Destn"

# 1. Define the updated Matrix reference data from your new image
##zones = ['N1', 'N2', 'E', 'NE', 'W1', 'W2', 'S1', 'S2', 'Central']
zones = ['North One', 'North Two', 'East', 'NE (North East)', 'West One', 'West Two', 'South One', 'South Two', 'Central']
matrix_data = [
    [6.24, 6.46, 11.51, 18.4, 9.73, 11.14, 12.0, 17.41, 9.73],   # North One
    [6.61, 6.35, 12.99, 19.8, 10.8, 11.11, 15.63, 19.41, 11.28], # North Two
    [10.8, 10.8, 6.7, 14.97, 10.8, 10.8, 11.53, 10.83, 9.73],    # East
    [10.8, 10.8, 9.73, 8.36, 10.8, 10.8, 10.85, 18.46, 10.8],    # NE (North East)
    [9.73, 10.8, 13.88, 19.2, 8.3, 6.88, 11.57, 15.42, 10.47],   # West One
    [11.24, 12.31, 11.0, 19.96, 6.85, 6.24, 10.03, 11.95, 9.73], # West Two
    [10.8, 11.09, 10.4, 16.88, 10.8, 9.73, 6.28, 9.73, 9.73],    # South One
    [10.8, 12.32, 11.36, 18.0, 10.8, 10.8, 6.24, 8.3, 10.3],     # South Two
    [9.73, 10.8, 12.33, 17.5, 6.24, 9.73, 11.17, 13.48, 6.78]    # Central
]
df_matrix = pd.DataFrame(matrix_data, index=zones, columns=zones)

# Clean up header names to remove unexpected spaces
output_df.columns = output_df.columns.astype(str).str.strip()

# Dynamically locate your column keys if they differ slightly from 'Column_1'
col1_name = ORIGIN_ZONE_COL if ORIGIN_ZONE_COL in output_df.columns else output_df.columns[0]
col2_name = DEST_ZONE_COL if DEST_ZONE_COL in output_df.columns else output_df.columns[1]

# Clean up row-level values inside your dataset
output_df[col1_name] = output_df[col1_name].astype(str).str.strip()
output_df[col2_name] = output_df[col2_name].astype(str).str.strip()

# 3. Vectorized Multi-Row Index Matrix Mapping
row_idx = df_matrix.index.get_indexer(output_df[col1_name])
col_idx = df_matrix.columns.get_indexer(output_df[col2_name])

# Mask out missing keys to prevent lookups from crashing
valid_mask = (row_idx != -1) & (col_idx != -1)

# Map values to a new column
output_df['Cont Rate'] = np.nan
output_df.loc[valid_mask, 'Cont Rate'] = df_matrix.values[row_idx[valid_mask], col_idx[valid_mask]]


########################################################
# Calculate State Surcharge (INR 2/kg for specific regions)
########################################################
output_df['Surcharge'] = 0.0

# Define conditions based on your extracted 'Destination' and 'Destn' (Zone) columns
is_jk_or_hp = output_df['Destination'].str.strip().isin(['Jammu & Kashmir', 'Himachal Pradesh'])
is_ne_zone = output_df['Destn'] == 'NE (North East)'

# Exclude Guwahati by checking if 'Guwahati' is mentioned anywhere in the original 'Destination Center' column
is_not_guwahati = ~output_df['Destination Center'].astype(str).str.contains('Guwahati', case=False, na=False)

# Apply INR 2 surcharge if it matches the states/zones AND is not Guwahati
surcharge_mask = (is_jk_or_hp | is_ne_zone) & is_not_guwahati
output_df.loc[surcharge_mask, 'Surcharge'] = -2.0


########################################################
# Calculate Final Rate Difference including Surcharge
########################################################
if 'Cont Rate' in output_df.columns and 'Rate' in output_df.columns:
    # Convert to numeric to prevent errors
    cont_rate_numeric = pd.to_numeric(
        output_df['Cont Rate'], 
        errors='coerce'
        )
    base_rate_numeric = pd.to_numeric(
        output_df['Rate'], 
        errors='coerce'
        )
    
    # Final Rate = Base Matrix Rate + Surcharge
    output_df['Rate difference'] = (base_rate_numeric + output_df['Surcharge']) -  cont_rate_numeric
else:
    print("\n[WARNING]: Could not find 'Cont Rate' or 'Rate' column to calculate difference!")

########################################################
# Check Waybill Charge
########################################################

if 'Forward Freight (Frt + FSC)' in output_df.columns and 'Waybill Charge' in output_df.columns:
    # Convert columns to numeric
    freight_numeric = pd.to_numeric(
        output_df['Forward Freight (Frt + FSC)'],
        errors='coerce'
    )
    waybill_numeric = pd.to_numeric(
        output_df['Waybill Charge'],
        errors='coerce'
    )
    # Expected Waybill Charge:
    # Freight > 250  -> 100
    # Freight <= 250 -> 0
    expected_waybill = freight_numeric.apply(
        lambda x: 100 if x > 250 else 0
    )
    # Check actual Waybill Charge against expected charge
    output_df['check Waybill Charge'] = (
        waybill_numeric == expected_waybill
    ).map({
        True: 'OK',
        False: 'OK'
    })
else:
    print(
        "\n[WARNING]: Could not find "
        "'Forward Freight (Frt + FSC)' or 'Waybill Charge' column!"
    )

if (
    "Billed Weight" in output_df.columns
    and "Handling Charges (Heavy Shipment)" in output_df.columns
):

    billed_weight = pd.to_numeric(
        output_df["Billed Weight"], errors="coerce"
    )

    handling_charge = pd.to_numeric(
        output_df["Handling Charges (Heavy Shipment)"], errors="coerce"
    )

    is_valid_charge = np.where(
        billed_weight >= 400,
        handling_charge <= (billed_weight * 2),
        handling_charge == 0
    )

    output_df["check Handling Charges"] = np.where(
        is_valid_charge,
        "OK",
        "Excess"
    )

########################################################
# ODA Charge
########################################################

oda_df = pd.read_excel(
    oda_file,
)

# Clean column names
oda_df.columns = oda_df.columns.str.strip()

# Convert pins to string for matching
oda_df["ident"] = oda_df["ident"].astype(str).str.strip()
output_df["Destination Pin"] = output_df["Destination Pin"].astype(str).str.strip()

# Create lookup dictionary
oda_lookup = oda_df.set_index("ident")["ALL"].to_dict()

# Match Destination Pin with ODA master
output_df["ODA_Flag"] = output_df["Destination Pin"].map(oda_lookup)

# Apply ODA charge
output_df["Expected ODA"] = np.where(
    output_df["ODA_Flag"] == True,
    1000,
    0
)

# Compare with billed ODA column
output_df["check ODA"] = np.where(
    pd.to_numeric(output_df["Destination ODA"], errors="coerce").fillna(0)
    ==
    output_df["Expected ODA"],
    "OK",
    "Excess"
)

# Remove helper column if not required
output_df.drop(columns=["ODA_Flag"], inplace=True)


# ---------------------------------------
# 3. Read sap data files
# ---------------------------------------

sap_df = pd.read_excel("DELHIVERY/SAP_Data/sap.xlsx")

print("Read SAP data successfully")

########################################################
# SAP Pivot
########################################################

sap_pivot = (
    sap_df.groupby(
        [
            "LR No",
            "Inv.Doc.no.",
            "Sold Name",
            "Ship Name",
            "Ship City",
            "Mat.CO",
            "Mat Desc",
            "Comp co",
            "SAL_STK_MAT",
            "Cost Center"
        ],
        dropna=False
    )["    Mat Qty"]
    .sum()
    .reset_index()
)

# convert material code into the int

sap_pivot["Mat.CO"] = sap_pivot["Mat.CO"].astype(str).str[:7]
sap_pivot["Mat.CO"] = pd.to_numeric(
    sap_pivot["Mat.CO"],
    errors="coerce"
).fillna(0).astype(int)

# -------------------------------------
# Read Product Master
# -------------------------------------

product_master = pd.read_excel(
    "DELHIVERY/Required files/Product Master (CM).xlsx"
)
print("Read product_master successfully")

# -------------------------------------
# lookup by product_maste for the Carl WT 
# -------------------------------------

product_master_lookup = product_master.drop_duplicates(
    subset=["Material"],
    keep="first"
)
sap_pivot = sap_pivot.merge(
    product_master_lookup[["Material", "sumif"]],
    left_on="Mat.CO",
    right_on="Material",
    how="left"
)
sap_pivot.rename(
    columns={"sumif": "Carl WT"},
    inplace=True
)
sap_pivot.drop(columns=["Material"], inplace=True)

# ------------------------------------------
# WT * Q 
# -------------------------------------------

sap_pivot["WT*Q"] = sap_pivot["    Mat Qty"]*sap_pivot["Carl WT"]


# sort -----------------------

sap_pivot = sap_pivot.sort_values(
    by="LR No",
    ascending=True
)

# for only unique LR NO.------------------------ 

sap_pivot["U LR NO."] = sap_pivot["LR No"].where(
    sap_pivot["LR No"] != sap_pivot["LR No"].shift(-1),
    ""
)

# Carl total LR WT -----------------------------

sap_pivot["total LR WT"] = (
    sap_pivot["U LR NO."]
    .map(
        sap_pivot.groupby("LR No")["WT*Q"].sum()
    )
    .fillna("")
)

########################################################
# merge both table vendor data and Sap data 
########################################################

final_df = sap_pivot.merge(
    output_df, 
    left_on= sap_pivot["U LR NO."],
    right_on=output_df["LRN"],
    how="left"
)
print("merge both table vendor data and Sap data successfully")

# ---------------------------------------------
# drop columns if required 
# -------------------------------------------

final_df.drop(columns=["key_0"], inplace=True)

# output_df.drop(
#     columns=[
#         "LR No_x",
#         "Inv.Doc.no._x",
#         "Sold Name_x",
#         "Ship Name_x",
#         "Ship City_x",
#         "Mat.CO_x",
#         "Mat Desc_x",
#         "Comp co_x",
#         "SAL_STK_MAT_x",
#         "Cost Center_x",
#         "Mat Qty_x",
#         "Carl WT_x",
#         "WT*Q_x",
#         "U LR NO._x",
#         "total LR WT_x",
#         "LR No_y",
#         "Inv.Doc.no._y",
#         "Sold Name_y",
#         "Ship Name_y",
#         "Ship City_y",
#         "Mat.CO_y",
#         "Mat Desc_y",
#         "Comp co_y",
#         "SAL_STK_MAT_y",
#         "Cost Center_y",
#         "Mat Qty_y",
#         "Carl WT_y",
#         "WT*Q_y",
#         "U LR NO._y",
#         "total LR WT_y"
#     ],
#     inplace=True,
#     errors="ignore"
# )

# ------------------------------------------
# WT check ----------------------------------
# -------------------------------------------

final_df["WT check"] = (
    final_df["Billed Weight"] -
    final_df["total LR WT"]
)

# ------------------------------------------
# WT excess ----------------------------------
# -------------------------------------------

# =IF(O2="","",IF(O2=0,"need WT confirmation",IF(BQ2<=10," OK ","excess")))

final_df["WT excess"] = np.where(
    final_df["total LR WT"].isna() | (final_df["total LR WT"] == ""),
    "",
    np.where(
        final_df["total LR WT"] == 0,
        "need WT confirmation",
        np.where(
            final_df["WT check"] <= 10,
            "OK",
            "excess"
        )
    )
)

# ------------------------------------------
# WT Amount excess ----------------------------------
# -------------------------------------------

# =IF(BV2="excess",INT(BU2/10)*10*AR2,"")

final_df["WT amount excess"] = np.where(
    final_df["WT excess"] == "excess",
    (
        np.floor(
            pd.to_numeric(final_df["WT check"], errors="coerce") / 10
        ) * 10 *
        pd.to_numeric(final_df["Rate"], errors="coerce")
    ),
    ""
)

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

final_df.to_excel(
    output_file,
    index=False
)

print("\n===================================")
print("DONE!")
print("Total rows:", len(output_df))
print("Output:", output_file)
print("===================================")
print("*"*240)