import os
import psycopg2
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get the database URL
DATABASE_URL = os.getenv("DATABASE_URL")

# List of tables to truncate
tables_to_truncate = ['transcripts', 'agenda']

try:
    # Connect to the PostgreSQL database
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True  # Ensure TRUNCATE runs immediately

    with conn.cursor() as cursor:
        for table in tables_to_truncate:
            cursor.execute(f'TRUNCATE TABLE {table} RESTART IDENTITY CASCADE;')
            print(f"Successfully truncated: {table}")

except Exception as e:
    print("Error truncating tables:", e)

finally:
    if conn:
        conn.close()
        print("Database connection closed.")
