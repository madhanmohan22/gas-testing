-- LPG Cylinder Periodic Testing Management System Schema

-- Cylinders table
CREATE TABLE IF NOT EXISTS cylinders (
    cylinder_id VARCHAR(50) PRIMARY KEY,
    manufacturer VARCHAR(100) NOT NULL,
    manufacturing_date DATE NOT NULL,
    last_test_date DATE NOT NULL,
    next_test_due DATE NOT NULL,
    batch_number VARCHAR(50) NOT NULL,
    current_stage VARCHAR(50) NOT NULL DEFAULT 'Registration',
    status VARCHAR(20) NOT NULL DEFAULT 'In Testing', -- In Testing / Passed / Failed / Rejected
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Stage logs table
CREATE TABLE IF NOT EXISTS stage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cylinder_id VARCHAR(50) REFERENCES cylinders(cylinder_id) ON DELETE CASCADE,
    stage_name VARCHAR(50) NOT NULL,
    parameters JSONB,
    stage_result VARCHAR(20) NOT NULL, -- Pass / Fail
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Audit log table
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cylinder_id VARCHAR(50) REFERENCES cylinders(cylinder_id) ON DELETE CASCADE,
    previous_stage VARCHAR(50),
    new_stage VARCHAR(50),
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
