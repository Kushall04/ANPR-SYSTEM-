"""
seed_db.py  –  Run once to populate demo data
Usage: python seed_db.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from database.db import init_db, get_db

DEMO_VEHICLES = [
    ("MH12AB1234", "Rahul Sharma",    "9876543210", "Car",   "Director's car"),
    ("DL3CAB5678", "Priya Mehta",     "9123456780", "SUV",   ""),
    ("KA05MN9999", "Suresh Kumar",    "9988776655", "Bike",  "Security staff"),
    ("GJ01AZ0001", "Anjali Patel",    "9000001111", "Car",   ""),
    ("TN09XY4321", "Venkat Rao",      "8888888888", "Truck", "Delivery truck"),
    ("MH01AA0001", "Test Vehicle",    "",           "Car",   "For testing"),
]

def seed():
    init_db()
    db = get_db()
    inserted = 0
    for plate, name, phone, vtype, notes in DEMO_VEHICLES:
        exists = db.execute("SELECT id FROM vehicles WHERE plate_number=?", (plate,)).fetchone()
        if not exists:
            db.execute(
                "INSERT INTO vehicles (plate_number, owner_name, phone, vehicle_type, notes) VALUES (?,?,?,?,?)",
                (plate, name, phone, vtype, notes)
            )
            inserted += 1
            print(f"  ✓ Added {plate} – {name}")
        else:
            print(f"  – Skipped {plate} (already exists)")
    db.commit()
    db.close()
    print(f"\n{inserted} vehicles inserted.")

if __name__ == "__main__":
    seed()
