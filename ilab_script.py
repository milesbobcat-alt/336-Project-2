
import sys
import json
import psycopg2
import pandas as pd


def main():
    conn = None

    try:
        # Receive query and database credentials through SSH
        data = json.loads(sys.stdin.readline())

        query = data["query"].strip()
        db_user = data["db_user"]
        db_password = data["db_password"]

        # Allow only SELECT statements
        if not query.lower().startswith("select"):
            print("Error: Only SELECT queries are allowed.")
            return

        if ";" in query.rstrip(";"):
            print("Error: Multiple SQL statements are not allowed.")
            return

        conn = psycopg2.connect(
            host="postgres.cs.rutgers.edu",
            port=5432,
            database=db_user,
            user=db_user,
            password=db_password
        )

        # Make the database transaction read-only
        conn.set_session(readonly=True)

        df = pd.read_sql_query(query, conn)

        print(df.to_string(index=False))

    except Exception as e:
        print("Error:", e)

    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
