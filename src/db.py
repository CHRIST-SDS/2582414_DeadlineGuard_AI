"""
Day 1 deliverable: the data schema for the whole project.
Run this once to create deadlineguard.db with two empty tables.
"""
import sqlite3

DB_PATH = "deadlineguard.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,                     -- nullable: a failed extraction still gets saved, flagged for review
    type TEXT,                      -- scholarship / internship / competition
    eligibility_criteria TEXT,      -- raw text, human-readable
    min_cgpa REAL,                  -- parsed numeric cutoff, nullable
    eligible_year TEXT,             -- e.g. "3,4" or "all"
    eligible_branch TEXT,           -- e.g. "CSE,ECE" or "all"
    deadline_date TEXT,             -- ISO format YYYY-MM-DD
    amount TEXT,                    -- stipend/prize, free text
    apply_link TEXT,
    source TEXT,                    -- which channel it came from
    confidence_flag TEXT,           -- 'high' / 'low' -> low routes to manual review
    raw_text TEXT,                  -- original extracted text, for debugging
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    cgpa REAL,
    branch TEXT,
    year INTEGER,
    category TEXT,                  -- general/OBC/SC/ST/EWS etc, if relevant
    domain_interest TEXT            -- free text, used for embedding match
);
"""

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")

if __name__ == "__main__":
    init_db()
