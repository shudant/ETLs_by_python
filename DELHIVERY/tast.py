import numpy as np
import pandas as pd


def process_and_audit_vas(df):
    """Executes full ETL logic and validation for Value Added Services (VAS)

    based on the baseline contract rules provided in the reference matrix image.
    """
    # Create a deep copy to preserve the original incoming shipment dataframe
    output_df = df.copy()

    # -------------------------------------------------------------------------
    # GLOBAL CONSTANTS & MATRIX CONFIGURATIONS
    # -------------------------------------------------------------------------
    MIN_CHARGEABLE_WT = 20.0  # S.N 2.a: Minimum Chargeable Wt
    MIN_CHARGEABLE_FREIGHT = 250.0  # S.N 2.b: Minimum Chargeable Freight
    FUEL_SURCHARGE_PCT = 0.00  # S.N 6: Fuel Surcharge (0%)
    FREE_STORAGE_DAYS = 15  # S.N 10.a: Free Storage Days

    # -------------------------------------------------------------------------
    # S.N 1: Waybill / Docket charges
    # Rule: Rs. 100/- per con
    # -------------------------------------------------------------------------
    if "Waybill Charges" in output_df.columns:
        actual_waybill = pd.to_numeric(
            output_df["Waybill Charges"], errors="coerce"
        )
        expected_waybill = 100.0
        output_df["check Waybill Charges"] = np.where(
            (actual_waybill.round(0) == expected_waybill)
            | (actual_waybill.round(0) == 0),
            "OK",
            "Excess",
        )

    # -------------------------------------------------------------------------
    # S.N 2.a & 2.b: Freight and Weight Base Minimums
    # -------------------------------------------------------------------------
    if "Billed Weight" in output_df.columns:
        output_df["Weight Baseline Audit"] = np.where(
            output_df["Billed Weight"] >= MIN_CHARGEABLE_WT,
            "Valid",
            "Below Minimum Contract Wt",
        )

    if "Basic Freight" in output_df.columns:
        actual_freight = pd.to_numeric(
            output_df["Basic Freight"], errors="coerce"
        )
        output_df["Freight Baseline Audit"] = np.where(
            actual_freight >= MIN_CHARGEABLE_FREIGHT, "Valid", "Below Minimum"
        )

    # -------------------------------------------------------------------------
    # S.N 4: ODA Charges
    # Rule: Rs. 1000/- per con
    # -------------------------------------------------------------------------
    if "ODA Charges" in output_df.columns:
        actual_oda = pd.to_numeric(output_df["ODA Charges"], errors="coerce")
        # Accept either contract charge (1000) or non-ODA shipment (0)
        output_df["check ODA Charges"] = np.where(
            (actual_oda.round(0) == 1000.0) | (actual_oda.round(0) == 0),
            "OK",
            "Excess",
        )

    # -------------------------------------------------------------------------
    # S.N 5: Volumetric Weight Calculation
    # Rule: 6 Kgs. per cubic feet. Chargeable weight = max(actual, volumetric)
    # -------------------------------------------------------------------------
    if all(
        col in output_df.columns
        for col in ["Cubic Feet", "Actual Weight", "Billed Weight"]
    ):
        calc_volumetric_wt = output_df["Cubic Feet"] * 6.0
        expected_chargeable_wt = np.maximum(
            output_df["Actual Weight"], calc_volumetric_wt
        )
        # Apply the 20kg floor ceiling from row 2.a
        expected_chargeable_wt = np.maximum(
            expected_chargeable_wt, MIN_CHARGEABLE_WT
        )

        output_df["check Volumetric Weight Setup"] = np.where(
            output_df["Billed Weight"].round(1)
            == expected_chargeable_wt.round(1),
            "OK",
            "Weight Discrepancy",
        )
        
    # -------------------------------------------------------------------------
    # S.N 6: Fuel Surcharge Audit
    # Rule: 0%
    # -------------------------------------------------------------------------
    if "Fuel Surcharge" in output_df.columns:
        actual_fuel = pd.to_numeric(
            output_df["Fuel Surcharge"], errors="coerce"
        )
        output_df["check Fuel Surcharge"] = np.where(
            actual_fuel.round(2) == FUEL_SURCHARGE_PCT, "OK", "Excess"
        )

    # -------------------------------------------------------------------------
    # S.N 8: Freight to Collect (FOD / FOP)
    # Rule: Rs. 250/- per con
    # -------------------------------------------------------------------------
    if "FOD Charges" in output_df.columns:
        actual_fod = pd.to_numeric(output_df["FOD Charges"], errors="coerce")
        output_df["check FOD Charges"] = np.where(
            (actual_fod.round(0) == 250.0) | (actual_fod.round(0) == 0),
            "OK",
            "Excess",
        )

    # -------------------------------------------------------------------------
    # S.N 9: Value to collect (cheque / DD)
    # Rule: Rs. 300/- per con
    # -------------------------------------------------------------------------
    if "Value to Collect Charges" in output_df.columns:
        actual_vtc = pd.to_numeric(
            output_df["Value to Collect Charges"], errors="coerce"
        )
        output_df["check Value to Collect Charges"] = np.where(
            (actual_vtc.round(0) == 300.0) | (actual_vtc.round(0) == 0),
            "OK",
            "Excess",
        )

    # -------------------------------------------------------------------------
    # S.N 10.b: Demurrage Charges Per day per con
    # Rule: Rs. 1/- per kg per day, minimum of Rs. 100/- per con per day, whichever is higher
    # Applies after free storage window (15 days)
    # -------------------------------------------------------------------------
    if all(
        col in output_df.columns
        for col in [
            "Storage Days",
            "Billed Weight",
            "Demurrage Charges",
        ]
    ):
        storage_days = pd.to_numeric(output_df["Storage Days"], errors="coerce")
        billed_weight = pd.to_numeric(
            output_df["Billed Weight"], errors="coerce"
        )
        actual_demurrage = pd.to_numeric(
            output_df["Demurrage Charges"], errors="coerce"
        )

        chargeable_days = np.maximum(0, storage_days - FREE_STORAGE_DAYS)

        # Base calculation: Rs 1 per kg per day vs flat Rs 100 per day minimum
        per_day_wt_charge = billed_weight * 1.0
        calculated_per_day_rate = np.maximum(per_day_wt_charge, 100.0)
        expected_demurrage = chargeable_days * calculated_per_day_rate

        output_df["check Demurrage Charges"] = np.where(
            (actual_demurrage.round(0) == expected_demurrage.round(0))
            | (actual_demurrage.round(0) == 0),
            "OK",
            "Excess",
        )

    # -------------------------------------------------------------------------
    # S.N 11: Environment Surcharge (For New Delhi bound shipments)
    # Rule: Nil
    # -------------------------------------------------------------------------
    if "Environment Surcharge" in output_df.columns:
        actual_env = pd.to_numeric(
            output_df["Environment Surcharge"], errors="coerce"
        )
        output_df["check Environment Surcharge"] = np.where(
            (actual_env.round(0) == 0) | (actual_env.isna()), "OK", "Excess"
        )

    # -------------------------------------------------------------------------
    # S.N 12: Handling Charges (Heavy Shipment per piece)
    # Rule: Billed Weight >= 400 Kgs -> Billed Weight * 2, Else -> 0 (or 0 is OK)
    # -------------------------------------------------------------------------
    if (
        "Billed Weight" in output_df.columns
        and "Handling Charges (Heavy Shipment)" in output_df.columns
    ):
        billed_weight_numeric = pd.to_numeric(
            output_df["Billed Weight"], errors="coerce"
        )
        handling_charge_numeric = pd.to_numeric(
            output_df["Handling Charges (Heavy Shipment)"], errors="coerce"
        )

        expected_handling_charge = billed_weight_numeric.apply(
            lambda x: x * 2 if x >= 400 else 0
        )

        actual_handling_rounded = handling_charge_numeric.round(0)
        expected_handling_rounded = expected_handling_charge.round(0)

        is_valid_charge = (
            actual_handling_rounded == expected_handling_rounded
        ) | (actual_handling_rounded == 0)

        output_df["check Handling Charges"] = is_valid_charge.map(
            {True: "OK", False: "Excess"}
        )

    # -------------------------------------------------------------------------
    # S.N 13: Appointment (Dedicated vehicle) charges
    # Rule: Rs. 2/- per kg, subject to minimum of Rs. 1000/- per con, per attempt,
    # whichever is higher (After getting client approval)
    # -------------------------------------------------------------------------
    if all(
        col in output_df.columns
        for col in ["Billed Weight", "Appointment Attempts", "Appointment Charges"]
    ):
        billed_weight_numeric = pd.to_numeric(
            output_df["Billed Weight"], errors="coerce"
        )
        attempts = pd.to_numeric(
            output_df["Appointment Attempts"], errors="coerce"
        )
        actual_appointment = pd.to_numeric(
            output_df["Appointment Charges"], errors="coerce"
        )

        # Max of (Rs 2/kg OR flat Rs 1000) multiplied by total delivery attempts
        base_appointment_rate = np.maximum(billed_weight_numeric * 2.0, 1000.0)
        expected_appointment = attempts * base_appointment_rate

        output_df["check Appointment Charges"] = np.where(
            (actual_appointment.round(0) == expected_appointment.round(0))
            | (actual_appointment.round(0) == 0),
            "OK",
            "Excess",
        )

    return output_df
