import sys
import os
import json
import getpass

import psycopg2
import pandas as pd


def get_database_credentials():
    """Use PostgreSQL environment settings, or the current iLab username."""
    db_user = os.environ.get("PGUSER") or getpass.getuser()
    db_password = os.environ.get("PGPASSWORD")

    # When running interactively, ask for the password without displaying it.
    # If stdin is redirected, libpq can use the user's ~/.pgpass file.
    if db_password is None and sys.stdin.isatty():
        db_password = getpass.getpass("PostgreSQL password: ")

    return db_user, db_password


def get_query_and_credentials():
    # Method 1: SQL supplied as the first command-line argument.
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:]).strip()
        db_user, db_password = get_database_credentials()
        return query, db_user, db_password

    # Method 2: JSON from database_llm.py, or plain SQL from stdin.
    input_text = sys.stdin.read().strip()
    if not input_text:
        raise ValueError("No SQL query was provided.")

    try:
        data = json.loads(input_text)
    except json.JSONDecodeError:
        # Plain SQL supplied through stdin.
        query = input_text
        db_user, db_password = get_database_credentials()
    else:
        # Preserve the existing database_llm.py SSH workflow.
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object containing the query.")
        query = data["query"].strip()
        db_user = data["db_user"]
        db_password = data["db_password"]

    return query, db_user, db_password


def main():
    conn = None

    try:
        query, db_user, db_password = get_query_and_credentials()

        # Allow only one SELECT statement.
        if not query or not query.lower().startswith("select"):
            raise ValueError("Only SELECT queries are allowed.")

        query_without_trailing_semicolon = query.rstrip().removesuffix(";").rstrip()
        if ";" in query_without_trailing_semicolon:
            raise ValueError("Multiple SQL statements are not allowed.")

        conn = psycopg2.connect(
            host="postgres.cs.rutgers.edu",
            port=5432,
            database=db_user,
            user=db_user,
            password=db_password
        )

        # Make the database transaction read-only.
        conn.set_session(readonly=True)

        df = pd.read_sql_query(query, conn)
        print(df.to_string(index=False))
        return 0

    except Exception as error:
        print("Error:", error)
        return 1

    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    sys.exit(main())
