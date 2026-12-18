"""Add fictional applications to an empty tracker, using dates relative to today."""
from datetime import date, timedelta

import db

# Company, role, source, status, days since applying, days until deadline, notes
SAMPLES = [
    ("Texas Instruments", "Analog Design Intern", "Campus", "OA", 7, 1, "Review op-amps and filters."),
    ("Bosch", "Embedded Systems Intern", "LinkedIn", "Interview", 16, 3, "Prepare the STM32 demonstration."),
    ("Tata Elxsi", "Graduate Engineer", "Campus", "Applied", 2, 8, "Upload semester transcripts."),
    ("Qualcomm", "Modem Software Intern", "Referral", "Applied", 5, None, "Follow up after a week."),
    ("Siemens", "Automation Intern", "Internshala", "OA", 8, 0, "Assessment closes tonight."),
    ("NVIDIA", "Verification Intern", "LinkedIn", "Rejected", 21, None, "Practice SystemVerilog."),
    ("Larsen & Toubro", "Electronics Trainee", "Campus", "Offer", 28, 5, "Reply to the offer."),
    ("Ather Energy", "BMS Intern", "Other", "Interview", 12, 2, "Discuss battery monitoring."),
    ("Wipro", "Project Engineer", "Campus", "Applied", 4, 12, ""),
    ("Synopsys", "VLSI Intern", "Referral", "Applied", 3, 9, "Review timing analysis."),
    ("Jio", "Network Engineer", "LinkedIn", "Rejected", 19, None, ""),
    ("Honeywell", "Firmware Intern", "Other", "Applied", 6, -1, "Check the portal for an update."),
    ("ISRO", "Student Project Trainee", "Other", "Applied", 1, 14, "Send faculty recommendation."),
    ("LogiNext", "Python Intern", "Internshala", "OA", 9, 6, "Practice SQL joins."),
    ("Infosys", "Systems Engineer", "Campus", "Applied", 2, None, ""),
]


def seed():
    db.init_db()
    today = date.today()
    rows = []
    for company, role, source, status, age, due, notes in SAMPLES:
        rows.append({
            "company": company, "role": role, "source": source, "status": status,
            "applied_on": (today - timedelta(days=age)).isoformat(),
            "deadline": (today + timedelta(days=due)).isoformat() if due is not None else None,
            "notes": notes,
        })
    return db.seed_if_empty(rows)


if __name__ == "__main__":
    print("Added 15 sample applications." if seed() else "Database already has entries. No changes made.")
