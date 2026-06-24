import sqlite3
import os

db_path = "./crm_database.db"

if os.path.exists(db_path):
    print("Database already exists. Skipping setup.")
    exit()

# Sample CRM database
data = [
    {"name": "Abel Valdez", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-03-30"},
    {"name": "Allan Kaufman", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-12-22"},
    {"name": "Brendan Copeland", "company_name": "Client Bank", "join_date": "2021-04-30"},
    {"name": "Carlo Caldwell", "company_name": "Client Government", "join_date": "2021-10-01"},
    {"name": "Cecily Pham", "company_name": "Client Government", "join_date": "2021-08-20"},
    {"name": "Christian Knight", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-06-22"},
    {"name": "Dan Shannon", "company_name": "Client Bank", "join_date": "2021-09-07"},
    {"name": "Darren Zimmerman", "company_name": "Client Government", "join_date": "2021-05-02"},
    {"name": "Elise Hodge", "company_name": "Client Bank", "join_date": "2021-09-03"},
    {"name": "Francesca Dotson", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-12-24"},
    {"name": "Guy Kemp", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-12-10"},
    {"name": "Hector Jacobs", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-07-18"},
    {"name": "Ismail Harmon", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-10-27"},
    {"name": "Jared Carrillo", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-09-24"},
    {"name": "Leighton Austin", "company_name": "Client Government", "join_date": "2021-09-08"},
    {"name": "Leo Alexander", "company_name": "Client Government", "join_date": "2021-07-23"},
    {"name": "Lorna Hodges", "company_name": "Client Government", "join_date": "2021-05-08"},
    {"name": "Lucille OConnor", "company_name": "Client Mobile Phone Manufacturer", "join_date": "2021-11-04"},
    {"name": "Lukas Pineda", "company_name": "Client Government", "join_date": "2021-08-08"},
    {"name": "Marina Nguyen", "company_name": "Client Bank", "join_date": "2021-11-17"},
    {"name": "Minnie Combs", "company_name": "Client Bank", "join_date": "2021-01-02"},
    {"name": "Mollie Frank", "company_name": "Client Bank", "join_date": "2021-06-02"},
    {"name": "Myrtle Ali", "company_name": "Client Bank", "join_date": "2021-09-05"}
]

data_tuples = [(d["name"], d["company_name"], d["join_date"]) for d in data]

# Connect to SQLite and create a table
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create a sample table with some initial data
cursor.execute("""
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,  -- ID of the user in the CRM database
    name TEXT,                                  -- Name of the user
    company_name TEXT,                          -- Name of the company the user works for, i.e. IDC's client name
    join_date DATE                              -- Date when the user logged for the first time into website, i.e. date of the first client event
)
""")

cursor.executemany("INSERT OR IGNORE INTO users (name, company_name, join_date) VALUES (?, ?, ?)", data_tuples)

# Create the table storing website statistics data
cursor.execute("""
CREATE TABLE website_statistics (
    user_id INTEGER,                            -- ID of the user in the CRM database
    day DATE,                                   -- Date of the "clicks"    
    clicks INTEGER                              -- Number of clicks on the website,
)
""")

# Log ETL execution
cursor.execute("""
CREATE TABLE IF NOT EXISTS etl_log (
    etl_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Date and time when the ETL process was executed
    status TEXT,                                  -- Result of the ETL process, i.e. "Success" or "Failed"
    executed_by TEXT                              -- Name of the user who executed the ETL process           
)
""")

conn.commit()
conn.close()

print("CRM database initialization complete.")