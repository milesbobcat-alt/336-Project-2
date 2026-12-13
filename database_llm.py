# database_llm.py

import getpass
import re
import json
import paramiko
from llama_cpp import Llama


with open("prompt.txt", "r", encoding="utf-8") as prompt_file:
    SCHEMA_PROMPT = prompt_file.read()

llm = Llama(
    model_path="microsoft_Phi-4-mini-instruct-Q4_K_M.gguf",
    n_ctx=4096,
    n_threads=4,
    verbose=False,
)


def extract_sql(text):
    """Extract exactly one SELECT statement and reject unsafe SQL."""
    matches = re.findall(
        r"<sql>(.*?)</sql>",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not matches:
        raise ValueError("No SQL block found.")
    if len(matches) != 1:
        raise ValueError("Expected exactly one SQL block.")

    sql = matches[0].strip()
    if not re.match(r"^SELECT\b", sql, flags=re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed.")

    if sql.endswith(";"):
        sql = sql[:-1].rstrip()

    if ";" in sql:
        raise ValueError("Only a single SQL statement is allowed.")

    dangerous_keywords = (
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "TRUNCATE",
        "GRANT",
        "REVOKE",
        "CALL",
        "EXEC",
        "EXECUTE",
        "MERGE",
        "COPY",
        "DO",
        "SET",
        "RESET",
        "VACUUM",
        "ANALYZE",
        "COMMENT",
        "CLUSTER",
        "REINDEX",
        "REFRESH",
    )
    keyword_pattern = r"\b(" + "|".join(dangerous_keywords) + r")\b"

    if re.search(keyword_pattern, sql, flags=re.IGNORECASE):
        raise ValueError("The query contains a dangerous SQL keyword.")

    if not sql:
        raise ValueError("The model generated an empty SQL statement.")

    return sql + ";"


def generate_sql(user_question):
    prompt = f"""
You are a PostgreSQL query generator.

Use only the following database schema and create/insert definitions:

{SCHEMA_PROMPT}

Rules:
- Return exactly one PostgreSQL SELECT statement.
- Put the statement inside exactly one <sql>...</sql> block.
- Return no explanations, comments, or Markdown fences.
- Do not generate INSERT, UPDATE, DELETE, DROP, CREATE, or ALTER statements.
- Use valid table and column names from the schema.
- For row-returning queries, include LIMIT 100.
- Do not add LIMIT to aggregate queries.
- End the statement with a semicolon.

User question:
{user_question}

Return the query using exactly this format:
<sql>SELECT ...;</sql>
"""

    response = llm(
        prompt,
        max_tokens=256,
        temperature=0.1,
    )

    generated_text = response["choices"][0]["text"]
    return extract_sql(generated_text)


def run_query_via_ssh(username, password, sql_query, db_user, db_password):
    ssh = paramiko.SSHClient()
    ssh.load_system_host_keys()
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())

    try:
        ssh.connect(
            hostname="ilab.cs.rutgers.edu",
            username=username,
            password=password,
            timeout=10
        )

        command = (
            "cd ~/project3 && "
            "source venv/bin/activate && "
            "python ilab_script.py"
        )

        stdin, stdout, stderr = ssh.exec_command(command)

        payload = {
            "query": sql_query,
            "db_user": db_user,
            "db_password": db_password
        }

        stdin.write(json.dumps(payload) + "\n")
        stdin.flush()
        stdin.channel.shutdown_write()

        output = stdout.read().decode()
        error = stderr.read().decode()
        exit_code = stdout.channel.recv_exit_status()

        if exit_code != 0:
            raise Exception(error or output or "Remote query failed")

        if "Error:" in output:
            raise Exception(output)

        return output

    finally:
        ssh.close()



def explain_results(question, sql_query, table_output):
    prompt = f"""
Answer the user's question using only the database results below.

Question:
{question}

SQL query:
{sql_query}

Database results:
{table_output}

Give a short, clear answer.
"""

    response = llm(
        prompt,
        max_tokens=256,
        temperature=0.2,
    )

    return response["choices"][0]["text"].strip()


def main():
    username = input("iLab username: ").strip()
    password = getpass.getpass("iLab password: ")

    db_user = input("PostgreSQL username: ")
    db_password = getpass.getpass("PostgreSQL password: ")

    print(
        "\nAsk a natural-language question about the database."
        "\nType exactly 'exit' to quit."
    )

    while True:
        question = input("\nQuestion: ").strip()

        if question == "exit":
            print("Goodbye.")
            break

        if not question:
            continue

        try:
            print("\nGenerating SQL...")
            sql_query = generate_sql(question)

            print("\nGenerated SQL:")
            print(sql_query)

            table_output = run_query_via_ssh(
                username,
                password,
                sql_query,
                db_user,
                db_password
            )

            print("\nDatabase results:")
            print(table_output)

            print("\nAnswer:")
            print(explain_results(question, sql_query, table_output))

        except Exception as error:
            print(f"\nError: {error}")


if __name__ == "__main__":
    main()
