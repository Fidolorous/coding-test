from modules.etl_test_modules import run_etl_pipeline

INPUT_FILE = "./test_files/website_statistics_data_2022_01.csv"
CRM_DATABASE = "./test_files/crm_database.db"
REPORT_FILE = "./test_files/clicks_share_by_month.csv"
REJECTED_FILE = "./test_files/rejected_rows.csv"

def main():
    print("Starting Task 2: Database ETL Pipeline...\n")
    
    run_etl_pipeline(
        input_csv=INPUT_FILE, 
        db_path=CRM_DATABASE, 
        report_output_path=REPORT_FILE,
        rejected_output_path=REJECTED_FILE
    )

if __name__ == "__main__":
    main()