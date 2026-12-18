
import sqlite3

DB_NAME = "dinesphere.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            city TEXT NOT NULL,
            cuisine TEXT NOT NULL,
            address TEXT,
            rating REAL,
            price_range TEXT,
            latitude REAL,
            longitude REAL,
            description TEXT
        )
    """)

    conn.commit()
    conn.close()


def get_all_restaurants():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM restaurants")
    restaurants = cursor.fetchall()

    conn.close()
    return restaurants
