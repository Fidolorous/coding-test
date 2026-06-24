import sqlite3
import getpass
import pandas as pd

input_file = "./test_files/website_statistics_data_2022_01.csv"
crm_database = "./test_files/crm_database.db"
report_file = "./test_files/clicks_share_by_month.csv"

#Main task is to load data to CRM database and create a report from it in CSV

# 01. Load the data from statistics file into the CRM database, table website_statistics
def extract(csv_path: str) -> pd.DataFrame:
    """Read the raw statistics file and normalise its shape
    
    Handles two quirks of the source file:
        - header/value whitespace (like ''day, name, clicks'')
        - non-zero-padded dates (like ''2022-01-1''), which we coerce to real dates 
    """

    #since the csv file is full with whitespaces after commas, skipintitialspace tells pandas to specifcially ignore spaces after the initial delimiter (which is the comma)
    df = pd.read_csv(csv_path, skipinitialspace=True)

    #strip() list comprehension shaves off any leading or trailing spaces
    df.columns = [c.strip() for c in df.columns]
    df["name"] = df['name'].str.strip()

    #this forces the day column to be the official daytime object, coerce turns bad data into NaT value and lets the script running.
    df['day'] = pd.to_datetime(df['day'], format="%Y-%m-%d", errors='coerce')
    df['clicks'] = pd.to_numeric(df["clicks"], errors='coerce')

    return df

def load_user_lookup(conn: sqlite3.Connection) -> pd.DataFrame:
    '''Return the CRM users as a name -> user_id lookup.'''

    #pd.read_sql_query catches the raw data and formats it into usable dataframe (spreadsheet)
    return pd.read_sql_query("SELECT user_id, name FROM users", conn)

def transform(raw: pd.DataFrame, users: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Map names to user_ids and split the data into valid vs. rejected rows.

    Returns ``(valid, rejected)`` where:
      - ``valid``    -> rows ready for `website_statistics` (user_id, day, clicks)
      - ``rejected`` -> rows we could not attribute (unknown name or bad day/clicks)

    This is the Transform part of ETL.
    """
    # Drop structurally broken rows first (unpar. day or clicks). This is where using coerce in the first function pays off.
    #.isna() is a method which comes with Pandas
    bad_rows = raw[raw["day"].isna() | raw["clicks"].isna()]
    
    clean = raw.dropna(subset=["day", "clicks"]).copy()

    #takes the clean csv data and match it on the users table by name, how=left keeps everything from the CSV (the left side), and attach their user_id to the row.
    merged = clean.merge(users, on="name", how="left")

    unmatched = merged[merged["user_id"].isna()]
    matched = merged[merged["user_id"].notna()].copy()

    #.astype(int) in the event of a single missing value, it turns the whole column into decimals (floats). This forces the IDs and clicks back into clean, whole numbers.
    matched["user_id"] = matched["user_id"].astype(int)
    matched["clicks"] = matched["clicks"].astype(int)
    #strftime is used since sqlite3 doesn't have a complex datetime type. returns the object into a formatted text string.
    matched["day"] = matched["day"].dt.strftime("%Y-%m-%d")
    # Trim the data to perfectly match the website_statistics table columns.
    valid = matched[["user_id", "day", "clicks"]]


    rejected = pd.concat([bad_rows, unmatched], ignore_index=True)
    return valid, rejected

def load(conn: sqlite3.Connection, valid: pd.DataFrame) -> int:
    """Load valid rows into `website_statistics`.

    Idempotent (The results don't stack.) for this source: we delete the days present in the batch before
    inserting, so re-running the same file does not create duplicates.
    """
    #targets the day column from the entire pandas dataframe, .unique() strips away all duplicates if needed
    days = tuple(valid["day"].unique())
    #connection made to SQLite
    cur = conn.cursor()
    #this evaulates to True as long there is one day in the days Tuple
    if days:
        #safety measure to not inject raw data to SQL database
        placeholders = ",".join("?" for _ in days)
        #We delete the old data first to guarantee that running the script multiple times never creates duplicate records, keeping your database perfectly accurate.
        cur.execute(f"DELETE FROM website_statistics WHERE day IN ({placeholders})", days)

    #executemany is used to insert the entire list of data in one batch
    cur.executemany(
        "INSERT INTO website_statistics (user_id, day, clicks) VALUES (?, ?, ?)",
        list(valid.itertuples(index=False, name=None)),
    )
    return cur.rowcount


#with this I can query SELECT * FROM etl_log ORDER BY run_date DESC LIMIT 5; and see the status of the run
def log_run(conn: sqlite3.Connection, status: str) -> None:
    conn.execute(
        "INSERT INTO etl_log (status, executed_by) VALUES (?, ?)",
        (status, getpass.getuser()),
    )

# 02. After the data is written to the database, create a report in CSV showing a share of clicks of each user by month

def build_monthly_report(conn: sqlite3.Connection, output_path: str) -> pd.DataFrame:
    """Report each user's share of clicks per month.

    share = user's clicks in the month / all clicks in that month.
    Joined back to `users` so the report is human-readable (name, company).
    """
    #in this query we join website_statistics table on users id with the users table
    df = pd.read_sql_query(
        """
        SELECT u.user_id,
               u.name,
               u.company_name,
               strftime('%Y-%m', ws.day) AS month,
               SUM(ws.clicks)            AS clicks
        FROM website_statistics ws
        JOIN users u ON u.user_id = ws.user_id
        GROUP BY u.user_id, u.name, u.company_name, month
        """,
        conn,
    )

    # Calculate the month's total clicks and paste that exact number onto every row.
    # This lets us easily divide the individual clicks by the monthly total straight across.
    month_totals = df.groupby("month")["clicks"].transform("sum")
    df["clicks_share"] = (df["clicks"] / month_totals).round(6)

    df = df.sort_values(["month", "clicks_share"], ascending=[True, False])
    df.to_csv(output_path, index=False)
    return df

def main() -> None:
    # Open the connection to the database
    conn = sqlite3.connect(crm_database)
    
    try:
        # --- THE ETL PIPELINE ---
        
        # 1. Read the messy CSV into a Pandas DataFrame
        raw = extract(input_file)
        
        # 2. Grab the user IDs from the database
        users = load_user_lookup(conn)
        
        # 3. Clean the data and split it into 'good' and 'bad' piles
        valid, rejected = transform(raw, users)

        # 4. Insert the good data into the database safely
        inserted = load(conn, valid)
        
        # 5. Record in our audit table that the pipeline worked
        log_run(conn, "Success")
        
        # 6. SAVE: Lock in the database changes permanently. 
        # (Without commit(), SQLite throws all our inserts away when the script ends!)
        conn.commit()

        # --- TERMINAL SUMMARY ---
        
        print(f"Rows in source file      : {len(raw)}")
        print(f"Rows loaded (attributed) : {inserted}")
        print(f"Rows rejected            : {len(rejected)}")
        
        # If rows were rejected, figure out exactly whose names are missing from the CRM
        if not rejected.empty:
            unknown = sorted(rejected["name"].dropna().unique())
            print(f"  Unknown names (not in CRM): {unknown}")

        # --- REPORTING ---
        
        # Generate the final CSV report using the newly loaded data
        report = build_monthly_report(conn, report_file)
        print(f"\nMonthly click-share report written to: {report_file}")
        
        # Print the top 10 rows to the screen for a quick visual check
        print(report.head(10).to_string(index=False))

        # SANITY CHECK: The percentages for each month should add up to exactly 100% (1.0).
        # This proves our transform math was correct.
        check = report.groupby("month")["clicks_share"].sum().round(6)
        print("\nValidation - share sum per month (should be 1.0):")
        print(check.to_string())

    except Exception as exc:
        # --- EMERGENCY BRAKES ---
        
        # ROLLBACK: If anything crashed, undo any half-finished database inserts.
        # This prevents corrupted data from being saved.
        conn.rollback()
        
        # Log the failure so we have a record of the crash
        log_run(conn, "Failed")
        conn.commit()
        
        print(f"ETL failed: {exc}")
        
        # Re-raise the error so the terminal still shows us the exact bug trace
        raise 
        
    finally:
        # --- CLEANUP ---
        
        # Always hang up the phone (close the connection), 
        # whether the script succeeded or crashed.
        conn.close()


if __name__ == "__main__":
    main()