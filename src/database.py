import psycopg2
from psycopg2 import sql

def connect_to_database(host, port, dbname, user, password):
    try:
        connection = psycopg2.connect(
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password,
            # Add client encoding parameters for UTF-8 support
            options=f"-c client_encoding=utf8"
        )
        # Ensure the connection uses UTF-8
        connection.set_client_encoding('UTF8')
        return connection
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return None

def user_exists(connection, email, password):
    try:
        cursor = connection.cursor()
        query = sql.SQL("SELECT * FROM App_users WHERE email = %s AND password = %s")
        cursor.execute(query, (email, password))
        user = cursor.fetchone()
        cursor.close()
        return user is not None
    except Exception as e:
        print(f"Error checking user existence: {e}")
        return False

def get_system_news(connection):
    """
    Retrieve news from the system_news table
    """
    try:
        cursor = connection.cursor()
        query = sql.SQL("""
            SELECT NewsID, Title, NewsText, CreatedAt, IsCritical 
            FROM system_news
            ORDER BY CreatedAt DESC
        """)
        cursor.execute(query)
        news = cursor.fetchall()
        cursor.close()
        return news
    except Exception as e:
        print(f"Error retrieving system news: {e}")
        return []