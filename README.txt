# LPG Cylinder Periodic Testing Management System
# Setup Instructions

## Step 1 — Install dependencies
pip install -r requirements.txt

## Step 2 — Initialize Database (run once)
python force_init.py

## Step 3 — Start the Simulator & Console Dashboard
python simulator.py

## To Stop
Press Ctrl+C in the terminal.

---
Database: CockroachDB (Cloud)
Regulated by: PESO (India)
Stages: Registration → Degassing → Visual → Internal → Hydro Test → Valve → Leak → Dispatch
