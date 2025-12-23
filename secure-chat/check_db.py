import sqlite3
import json

def check_db():
    try:
        conn = sqlite3.connect('chat_logs.db')
        c = conn.cursor()
        c.execute("SELECT * FROM logs")
        rows = c.fetchall()
        print(f"Total entries in database: {len(rows)}")
        for row in rows:
            print("-" * 20)
            print(f"ID: {row[0]}")
            print(f"Sender: {row[1]}")
            print(f"Recipient SID: {row[2]}")
            # The encrypted_payload should look like a Fernet token (server-side encryption)
            print(f"Encrypted Payload (Server View): {row[3][:50]}...")
        conn.close()
    except Exception as e:
        print(f"Error checking database: {e}")

if __name__ == "__main__":
    check_db()
