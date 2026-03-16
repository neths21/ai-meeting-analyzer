import os
import psycopg2
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
database_url = os.getenv('DATABASE_URL')

try:
    conn = psycopg2.connect(database_url)
    cur = conn.cursor()

    # Fetch only transcript fields
    cur.execute("SELECT transcript0, transcript1 FROM transcripts;")
    rows = cur.fetchall()

    for idx, (t0, t1) in enumerate(rows, start=1):
        print(f"--- Transcript {idx} ---")
        if t0:
            print(t0.strip())
        if t1:
            print(t1.strip())
        print()

except Exception as e:
    print("Error:", e)

finally:
    if 'conn' in locals() and conn:
        conn.close()
