
import pandas as pd
#####################################
### search the data in sql ##
#####################################

def sql_lookup(
    output_df,
    engine,
    table_name,
    local_match_col,
    sql_match_col,
    sql_return_col,
    output_col
):
    """
    Match a local DataFrame column against a SQL column
    and return a SQL column into a new output column.

    Parameters:
        output_df       : Pandas DataFrame
        engine          : SQLAlchemy engine
        table_name      : SQL table name
        local_match_col : Column in output_df used for matching
        sql_match_col   : SQL column used for matching
        sql_return_col  : SQL column to retrieve
        output_col      : Name of the new column in output_df

    Returns:
        Updated output_df
    """

    # Check local column exists
    if local_match_col not in output_df.columns:
        print(f"ERROR: '{local_match_col}' not found in output_df.")
        return output_df

    print(
        f"Matching '{local_match_col}' "
        f"-> SQL '{sql_match_col}' "
        f"-> Output '{output_col}'"
    )

    # --------------------------------------------------
    # Get required SQL columns
    # --------------------------------------------------

    sql_query = f"""
        SELECT
            [{sql_match_col}],
            [{sql_return_col}]
        FROM {table_name}
    """

    db_df = pd.read_sql(sql_query, con=engine)

    # --------------------------------------------------
    # Clean matching columns
    # --------------------------------------------------

    output_df[local_match_col] = (
        output_df[local_match_col]
        .astype("string")
        .str.strip()
    )

    db_df[sql_match_col] = (
        db_df[sql_match_col]
        .astype("string")
        .str.strip()
    )

    # --------------------------------------------------
    # Remove duplicate SQL keys
    # Keeps first matching record
    # --------------------------------------------------

    db_df = db_df.drop_duplicates(
        subset=[sql_match_col],
        keep="first"
    )

    # --------------------------------------------------
    # Create lookup
    # --------------------------------------------------

    lookup = db_df.set_index(sql_match_col)[sql_return_col]

    # --------------------------------------------------
    # Match and create output column
    # --------------------------------------------------

    output_df[output_col] = (
        output_df[local_match_col]
        .map(lookup)
    )

    print(
        f"Completed: {output_col} "
        f"({output_df[output_col].notna().sum()} matches)"
    )

    return output_df

