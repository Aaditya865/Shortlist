CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    role TEXT,
    source TEXT CHECK (source IN ('LinkedIn','Internshala','Campus','Referral','Other')),
    applied_on DATE,
    deadline DATE,
    status TEXT DEFAULT 'Applied' CHECK (status IN ('Applied','OA','Interview','Offer','Rejected')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (length(trim(company)) > 0),
    CHECK (deadline IS NULL OR applied_on IS NULL OR deadline >= applied_on)
);

CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
CREATE INDEX IF NOT EXISTS idx_applications_deadline ON applications(deadline);
