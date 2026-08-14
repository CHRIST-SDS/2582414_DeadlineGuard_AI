"""
Eligibility matching — two layers, exactly like the pipeline diagram:

  Layer 1 (hard rule filter): CGPA cutoff. Binary pass/fail, no ambiguity.
  Layer 2 (soft similarity):  how well the opportunity's eligibility text
                               matches the student's profile/interests,
                               using sentence embeddings (semantic, not
                               just keyword matching).

Usage:
    python src/match.py
"""
import os
import sqlite3
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "deadlineguard.db")

# Loaded once, reused for every comparison (downloads ~80MB the first
# time you run this — needs internet, only happens once, then it's cached)
_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def get_opportunities():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM opportunities").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def passes_hard_filter(student: dict, opp: dict) -> tuple[bool, str]:
    """Returns (passes, reason). CGPA is the only hard filter for now —
    year/branch aren't extracted as separate structured fields yet, so
    they're handled by the soft similarity layer instead."""
    min_cgpa = opp.get("min_cgpa")
    if min_cgpa is not None:
        try:
            if student["cgpa"] < float(min_cgpa):
                return False, f"CGPA {student['cgpa']} below required {min_cgpa}"
        except (TypeError, ValueError):
            pass  # min_cgpa wasn't a clean number, skip the filter rather than guess
    return True, "passes hard filter"


def relevance_score(student: dict, opp: dict) -> float:
    """Semantic similarity between the student's profile and the
    opportunity's eligibility text. Returns 0-1, higher = more relevant."""
    from sentence_transformers import util
    model = get_model()
    student_text = f"{student['branch']} student, year {student['year']}, interested in {student['domain_interest']}"
    opp_text = f"{opp.get('title', '')}. {opp.get('eligibility_criteria', '')}"

    emb1 = model.encode(student_text, convert_to_tensor=True)
    emb2 = model.encode(opp_text, convert_to_tensor=True)
    score = util.cos_sim(emb1, emb2).item()
    return round(score, 3)


def days_until_deadline(deadline_date: str):
    """Returns days remaining until deadline, or None if no valid date."""
    if not deadline_date:
        return None
    try:
        deadline = datetime.strptime(deadline_date, "%Y-%m-%d").date()
        return (deadline - date.today()).days
    except (ValueError, TypeError):
        return None


def urgency_score(deadline_date: str) -> float:
    """Converts days-remaining into a 0-1 urgency score. Sooner deadline
    = higher urgency. No deadline stated = moderate/neutral urgency
    (0.3) rather than 0, since 'no clear deadline' shouldn't rank an
    opportunity as low priority — the info might just be missing, not
    genuinely non-urgent."""
    days = days_until_deadline(deadline_date)
    if days is None:
        return 0.3
    if days < 0:
        return 0.0  # deadline already passed
    if days == 0:
        return 1.0
    return round(max(0.0, min(1.0, 1 - (days / 30))), 3)


def priority_score(relevance: float, deadline_date: str) -> float:
    """Combines relevance (how good a fit) with urgency (how soon it's
    due) into one ranking number. Weighted toward relevance (60%) so a
    poor-fit opportunity doesn't outrank a great-fit one just because
    it's due sooner."""
    urgency = urgency_score(deadline_date)
    return round((0.6 * relevance) + (0.4 * urgency), 3)


def match_student(student: dict, opportunities: list) -> list:
    """Runs both layers for one student against all opportunities.
    Returns results sorted by priority (eligible first, then highest
    priority score — relevance + urgency combined)."""
    results = []
    for opp in opportunities:
        passed, reason = passes_hard_filter(student, opp)
        relevance = relevance_score(student, opp) if passed else 0.0
        deadline = opp.get("deadline_date")
        priority = priority_score(relevance, deadline) if passed else 0.0
        results.append({
            "id": opp.get("id"),
            "title": opp.get("title"),
            "type": opp.get("type"),
            "deadline": deadline,
            "days_remaining": days_until_deadline(deadline),
            "amount": opp.get("amount"),
            "apply_link": opp.get("apply_link"),
            "eligible": passed,
            "reason": reason,
            "relevance_score": relevance,
            "priority_score": priority
        })
    # Eligible ones first, then by priority score descending
    results.sort(key=lambda r: (not r["eligible"], -r["priority_score"]))
    return results


if __name__ == "__main__":
    # Three deliberately different test profiles to stress-test the logic
    test_students = [
        {"name": "Should Match All", "cgpa": 9.2, "branch": "Computer Science",
         "year": 4, "domain_interest": "data analytics and software development"},
        {"name": "Should Be Rejected (low CGPA)", "cgpa": 6.0, "branch": "Computer Science",
         "year": 4, "domain_interest": "data analytics"},
        {"name": "Partial Match", "cgpa": 8.5, "branch": "Mechanical Engineering",
         "year": 2, "domain_interest": "mechanical design"},
    ]

    opportunities = get_opportunities()
    if not opportunities:
        print("No opportunities in database yet. Run src/run_extraction.py first.")
        exit()

    print(f"Testing {len(test_students)} profiles against {len(opportunities)} opportunities...\n")

    for student in test_students:
        print(f"{'='*60}")
        print(f"Student: {student['name']} (CGPA {student['cgpa']}, {student['branch']}, Year {student['year']})")
        print(f"{'='*60}")
        results = match_student(student, opportunities)
        for r in results:
            status = "✓ ELIGIBLE" if r["eligible"] else "✗ REJECTED"
            print(f"  [{status}] {r['title']}")
            print(f"      Priority: {r['priority_score']}  |  Relevance: {r['relevance_score']}  |  {r['reason']}")
        print()
