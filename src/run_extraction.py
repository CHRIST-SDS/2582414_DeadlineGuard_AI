"""
Batch runner — processes every .txt, image (.jpg/.png), AND email (.eml)
file in data/sample_notices/, extracts structured data from each, and
saves results into the database.

Usage:
    python src/run_extraction.py

Image files go through OCR first (src/ocr.py). Email (.eml) files go
through Python's built-in email parser to pull out just the readable
body text (stripping headers, HTML tags, attachments). All three input
types then go through the same LLM extraction prompt.
"""
import os
import sqlite3
import glob
import email
from email import policy
from extract import extract_notice
from ocr import image_to_text

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "sample_notices")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "deadlineguard.db")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")


def eml_to_text(filepath: str) -> str:
    """Extracts the readable body text from a .eml email file, stripping
    headers and any HTML markup, so only the actual notice content goes
    to the LLM (headers/HTML would just add noise)."""
    with open(filepath, "rb") as f:
        msg = email.message_from_binary_file(f, policy=policy.default)

    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body = part.get_content()
                break
        if not body:
            # Fall back to HTML part, stripped of tags, if no plain text exists
            for part in msg.walk():
                if part.get_content_type() == "text/html":
                    import re
                    html = part.get_content()
                    body = re.sub(r"<[^>]+>", " ", html)
                    break
    else:
        body = msg.get_content()

    subject = msg.get("Subject", "")
    return f"Subject: {subject}\n\n{body.strip()}"


def save_to_db(data: dict):
    conn = sqlite3.connect(DB_PATH)
    # Remove any existing row from this same source file first, so
    # re-running extraction (e.g. after editing a notice, or just
    # running the script twice) never creates duplicate opportunities —
    # each source file always maps to exactly one row.
    conn.execute("DELETE FROM opportunities WHERE source = ?", (data.get("source"),))
    conn.execute("""
        INSERT INTO opportunities
        (title, type, eligibility_criteria, min_cgpa, deadline_date,
         amount, apply_link, source, confidence_flag, raw_text)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("title"), data.get("type"), data.get("eligibility_criteria"),
        data.get("min_cgpa"), data.get("deadline_date"), data.get("amount"),
        data.get("apply_link"), data.get("source"), data.get("confidence_flag"),
        data.get("raw_text")
    ))
    conn.commit()
    conn.close()


def run_batch():
    txt_files = glob.glob(os.path.join(DATA_DIR, "*.txt"))
    image_files = [
        f for ext in IMAGE_EXTENSIONS
        for f in glob.glob(os.path.join(DATA_DIR, f"*{ext}"))
    ]
    email_files = glob.glob(os.path.join(DATA_DIR, "*.eml"))
    all_files = txt_files + image_files + email_files

    if not all_files:
        print(f"No notices found in {DATA_DIR}")
        print("Add your collected notices there first (see that folder's README.md)")
        return

    print(f"Found {len(txt_files)} text notice(s), {len(image_files)} image notice(s), "
          f"and {len(email_files)} email notice(s). Extracting...\n")

    results = []
    for filepath in all_files:
        filename = os.path.basename(filepath)
        is_image = filepath.lower().endswith(IMAGE_EXTENSIONS)
        is_email = filepath.lower().endswith(".eml")

        if is_image:
            print(f"Processing {filename} (running OCR first)...")
            text = image_to_text(filepath)
            if not text:
                print(f"  ⚠ OCR found no readable text — skipping\n")
                continue
        elif is_email:
            print(f"Processing {filename} (parsing email)...")
            try:
                text = eml_to_text(filepath)
            except Exception as e:
                print(f"  ⚠ Couldn't parse email file: {e} — skipping\n")
                continue
        else:
            print(f"Processing {filename}...")
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()

        data = extract_notice(text, source=filename)

        # OCR-sourced notices get downgraded to low confidence even if the
        # extraction itself looked clean — OCR errors (like "Mert" instead
        # of "Merit") can silently corrupt otherwise well-formed JSON, so
        # these always need a human glance before trusting them fully.
        if is_image and data.get("confidence_flag") == "high":
            data["confidence_flag"] = "low"
            data["parse_error"] = "OCR-sourced — auto-flagged for manual review"

        try:
            save_to_db(data)
            results.append((filename, data))
            flag = data.get("confidence_flag")
            marker = "✓" if flag == "high" else "⚠ NEEDS REVIEW"
            print(f"  → {data.get('title')} [{marker}]\n")
        except Exception as e:
            print(f"  ✗ FAILED to save {filename}: {e}")
            print(f"     Skipping this one, continuing with the rest...\n")
            continue

    high_conf = sum(1 for _, d in results if d.get("confidence_flag") == "high")
    print(f"Done. {high_conf}/{len(results)} extracted with high confidence.")
    print(f"Results saved to {DB_PATH}")


if __name__ == "__main__":
    run_batch()
