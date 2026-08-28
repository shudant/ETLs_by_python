def extract_and_insert_col(output_df, target_col, new_col):
    """Finds the target_col, splits its string values by a hyphen,

    and inserts the text after the hyphen into new_col directly next to it.
    """
    if target_col in output_df.columns:
        # 1. Find the column index position of target_col and add 1
        idx = output_df.columns.get_loc(target_col) + 1

        # 2. Safely convert to string, split at '-' and take the text after the hyphen
        extracted_numbers = output_df[target_col].astype(str).str.split("-").str

        # 3. Insert the new column right after target_col
        output_df.insert(idx, new_col, extracted_numbers)
    else:
        print(
            f"\n[WARNING]: Could not find column '{target_col}' in the DataFrame!"
        )
        print(f"Available columns are: {list(output_df.columns)}")

    return output_df
