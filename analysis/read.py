import os
import psycopg2
import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get database connection string from environment
database_url = os.getenv('DATABASE_URL')

# Connect and read from the agenda table
try:
    conn = psycopg2.connect(database_url)
    print("Connection successful.")

    # SQL query to fetch agenda data
    query = "SELECT * FROM agenda;"

    # Read data into a DataFrame
    agenda_df = pd.read_sql_query(query, conn)

    # Display the DataFrame
    print(agenda_df)

except Exception as e:
    print("Error:", e)

finally:
    if 'conn' in locals() and conn:
        conn.close()
        print("Connection closed.")
