
import sys
import getpass
import psycopg2
import pandas as pd

def main():
    if len(sys.argv) < 2:
        print('Usage: python ilab_script.py "SELECT query;"')
        return

    query = sys.argv[1].strip()

    if not query.lower().startswith("select"):
        print("Only SELECT queries are allowed.")
        return

    try:
        password = getpass.getpass("PostgreSQL password: ")

        conn = psycopg2.connect(
            host="postgres.cs.rutgers.edu",
            database="knr58",
            user="knr58",
            password=password
        )

        df = pd.read_sql_query(query, conn)
        print(df.to_string(index=False))
        conn.close()

    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    main()
