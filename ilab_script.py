
import sys
import psycopg2
import pandas as pd

def main():
    query = sys.stdin.read().strip()

    if not query.lower().startswith("select"):
        print("Only SELECT queries are allowed.")
        return

    try:
        conn = psycopg2.connect(
            host="postgres.cs.rutgers.edu",
            database="knr58",
            user="knr58"
        )

        df = pd.read_sql_query(query, conn)
        print(df.to_string(index=False))
        conn.close()

    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    main()
