Python Invoice Automation System

Overview
A production-ready Python automation system that:
- Reads invoice data from CSV
- Generates professional PDF invoices
- Archives old invoices automatically
- Maintains execution logs
- Runs via Windows Task Scheduler

Features
- CSV change detection
- PDF invoice generation
- Automatic archiving
- Logging & error tracking
- Config-driven setup
- Scheduler-friendly

Project Structure
src/ → Main automation script
sample_data/ → Sample CSV file
output_example/ → Sample generated invoices
logs_example/ → Sample execution logs

How to Run
```bash
pip install -r requirements.txt
python src/generate_invoices.py
