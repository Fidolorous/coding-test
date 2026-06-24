import sqlite3
import getpass
import pandas as pd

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

def run_etl_pipeline(input_csv: str, db_path: str, report_output_path: str, rejected_output_path: str) -> None:
    """Orchestrates the entire ETL pipeline using provided file paths."""
    conn = sqlite3.connect(db_path)
    
    try:
        # --- THE ETL PIPELINE ---
        raw = extract(input_csv)
        users = load_user_lookup(conn)
        valid, rejected = transform(raw, users)

        inserted = load(conn, valid)
        log_run(conn, "Success")
        conn.commit()

        # --- TERMINAL SUMMARY ---
        print(f"Rows in source file      : {len(raw)}")
        print(f"Rows loaded (attributed) : {inserted}")
        print(f"Rows rejected            : {len(rejected)}")
        
        if not rejected.empty:
            unknown = sorted(rejected["name"].dropna().unique())
            print(f"  Unknown names (not in CRM): {unknown}")
            
            rejected.to_csv(rejected_output_path, index=False)
            print(f"  -> Saved rejected rows to '{rejected_output_path}'")

        # --- REPORTING ---
        report = build_monthly_report(conn, report_output_path)
        print(f"\nMonthly click-share report written to: {report_output_path}")
        print(report.head(10).to_string(index=False))

        check = report.groupby("month")["clicks_share"].sum().round(6)
        print("\nValidation - share sum per month (should be 1.0):")
        print(check.to_string())

    except Exception as exc:
        # --- EMERGENCY BRAKES ---
        conn.rollback()
        log_run(conn, "Failed")
        conn.commit()
        print(f"ETL failed: {exc}")
        raise 
        
    finally:
        conn.close()