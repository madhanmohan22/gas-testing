import psycopg2

URL = "postgresql://brock:rIuoWBIg_hNbNom7smybKA@lovely-gecko-22540.j77.aws-ap-south-1.cockroachlabs.cloud:26257/defaultdb?sslmode=require"

SCHEMA = """
CREATE TABLE IF NOT EXISTS cylinders (
    cylinder_id VARCHAR(50) PRIMARY KEY,
    manufacturer VARCHAR(100) NOT NULL,
    manufacturing_date DATE NOT NULL,
    last_test_date DATE NOT NULL,
    next_test_due DATE NOT NULL,
    batch_number VARCHAR(50) NOT NULL,
    current_stage VARCHAR(50) NOT NULL DEFAULT 'Registration',
    status VARCHAR(20) NOT NULL DEFAULT 'In Testing',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cylinder_id VARCHAR(50) REFERENCES cylinders(cylinder_id) ON DELETE CASCADE,
    stage_name VARCHAR(50) NOT NULL,
    parameters JSONB,
    stage_result VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cylinder_id VARCHAR(50) REFERENCES cylinders(cylinder_id) ON DELETE CASCADE,
    previous_stage VARCHAR(50),
    new_stage VARCHAR(50),
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
"""

def force_init():
    print("Forcing database initialization using raw SQL...")
    try:
        conn = psycopg2.connect(URL)
        conn.autocommit = True
        cur = conn.cursor()
        cur.execute(SCHEMA)
        print("Tables created successfully using raw SQL.")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Force init failed: {e}")

if __name__ == "__main__":
    force_init()
