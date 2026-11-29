import psycopg2

DB_HOST = "localhost"
DB_NAME = "marsdata"
DB_USER = "postgres"
DB_PASSWORD = "postgres"
DB_PORT = "5434"

SQL_FILE_PATH = "psql.txt"  

def run_sql_file(file_path, conn):
    with open(file_path, 'r', encoding='utf-8') as file:
        sql_content = file.read()
    
    sql_commands = [cmd.strip() for cmd in sql_content.split(';') if cmd.strip()]

    with conn.cursor() as cur:
        for command in sql_commands:
            try:
                cur.execute(command)
                print(f"Executed: {command[:60]}...")
            except Exception as e:
                print(f"Failed to execute: {command[:60]}...\nError: {e}")
        conn.commit()
        print("Success!")

def main():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT
        )
        print("Connected to the database.")
        run_sql_file(SQL_FILE_PATH, conn)
    except Exception as e:
        print(f"Connection failed: {e}")
    finally:
        if 'conn' in locals() and conn:
            conn.close()
            print("Connection closed.")

if __name__ == "__main__":
    main()
