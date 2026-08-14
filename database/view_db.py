import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "anpr.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

print("\n--- VEHICLES TABLE ---")

cur.execute("SELECT plate_number, owner_name FROM vehicles")

rows = cur.fetchall()

for row in rows:
    print("Plate:", row[0], "| Owner:", row[1])

print("\n--- SCAN LOGS TABLE ---")

cur.execute("SELECT plate_number, status FROM scan_logs")

rows = cur.fetchall()

for row in rows:
    print("Plate:", row[0], "| Status:", row[1])

conn.close()