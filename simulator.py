import time
import random
import uuid
import psycopg2
import sys
from datetime import datetime, date
from services.testing_service import TestingService
from exceptions import LPGTestingError

URL = "postgresql://brock:rIuoWBIg_hNbNom7smybKA@lovely-gecko-22540.j77.aws-ap-south-1.cockroachlabs.cloud:26257/defaultdb?sslmode=require"

def print_banner():
    print("\n" + "="*60)
    print("  🏭 REAL-TIME LPG CYLINDER PERIODIC TESTING SYSTEM")
    print("     PESO (INDIA) COMPLIANT MANAGEMENT SYSTEM")
    print("="*60 + "\n")

def get_stats(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT status, COUNT(*) FROM cylinders GROUP BY status")
        stats = dict(cur.fetchall())
        cur.execute("SELECT current_stage, COUNT(*) FROM cylinders WHERE status = 'In Testing' GROUP BY current_stage")
        stages = dict(cur.fetchall())
        return stats, stages

def run_simulator():
    print_banner()
    print(f"Connecting to database...")
    try:
        conn = psycopg2.connect(URL)
        service = TestingService(conn)
    except Exception as e:
        print(f"Failed to connect: {e}")
        return

    try:
        while True:
            # 1. Register a new cylinder
            cylinder_id = f"LPG-{uuid.uuid4().hex[:8].upper()}"
            manufacturer = random.choice(["HP Gas", "Indane", "Bharat Gas"])
            batch = f"BATCH-{random.randint(100, 999)}"
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] [NEW] Registering: {cylinder_id} ({manufacturer})")
            try:
                service.register_cylinder(
                    cylinder_id=cylinder_id,
                    manufacturer=manufacturer,
                    manufacturing_date=date.today(),
                    batch_number=batch
                )

                # 2. Progress through stages
                stages = [
                    ("Degassing", lambda cid: service.degassing(cid, random.uniform(0.1, 0.4), True)),
                    ("Visual Inspection", lambda cid: service.visual_inspection(cid, random.randint(0, 3), False, random.randint(0, 3), False, "INS-001")),
                    ("Internal Inspection", lambda cid: service.internal_inspection(cid, random.randint(0, 2), random.uniform(0.1, 1.0))),
                    ("Hydro Test", lambda cid: service.hydro_test(cid, 25.5, 5.2, random.uniform(1.5, 5.0), False)),
                    ("Valve Replacement", lambda cid: service.valve_replacement(cid, "F-Type", "V-99", 150.0, "Pass")),
                    ("Leak Test", lambda cid: service.leak_test(cid, False, "Water Bath")),
                    ("Painting & Dispatch", lambda cid: service.painting_and_dispatch(cid, "Done", date.today()))
                ]

                for stage_name, stage_func in stages:
                    # Randomize failure chance at certain stages for realism
                    if stage_name == "Visual Inspection" and random.random() < 0.1:
                         # Force fail
                         stage_func = lambda cid: service.visual_inspection(cid, 10, False, 10, True, "INS-001")
                    elif stage_name == "Hydro Test" and random.random() < 0.05:
                         stage_func = lambda cid: service.hydro_test(cid, 25.5, 5.2, 15.0, True)

                    time.sleep(1) 
                    print(f"    -> Progress: {stage_name}")
                    stage_func(cylinder_id)
                
                print(f"[{datetime.now().strftime('%H:%M:%S')}] [SUCCESS] {cylinder_id} PASSED & DISPATCHED")

            except LPGTestingError as e:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] [REJECTED] {cylinder_id} FAILED: {e}")
            
            # Print periodic summary
            stats, stages = get_stats(conn)
            print("\n" + "-"*40)
            print(f"  PLANT SUMMARY:")
            print(f"  Total Passed: {stats.get('Passed', 0)} | Rejected: {stats.get('Rejected', 0)}")
            print(f"  In Testing:   {stats.get('In Testing', 0)}")
            if stages:
                print(f"  Work in Progress: {', '.join([f'{k}:{v}' for k,v in stages.items()])}")
            print("-"*40 + "\n")

            time.sleep(5)

    except KeyboardInterrupt:
        print("\nSimulator stopped by user.")
    finally:
        conn.close()

if __name__ == "__main__":
    run_simulator()
