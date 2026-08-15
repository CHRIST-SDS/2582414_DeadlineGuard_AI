"""
DeadlineGuard AI — Student Dashboard
"""
import streamlit as st
import sys
import os
import json
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from match import get_opportunities, match_student, days_until_deadline

st.set_page_config(page_title="DeadlineGuard AI", page_icon="🎓", layout="wide")

PROFILE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "my_profile.json")


def clean_html_field(text) -> str:
    """Strips blank lines/collapses whitespace, AND escapes < > characters
    from any AI-extracted text before it goes into an HTML card."""
    import html
    if not text:
        return ""
    collapsed = " ".join(str(text).split())
    return html.escape(collapsed)


def delete_opportunity(opp_id: int):
    import sqlite3
    db_path = os.path.join(os.path.dirname(__file__), "..", "deadlineguard.db")
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM opportunities WHERE id = ?", (opp_id,))
    conn.commit()
    conn.close()


def load_saved_profile() -> dict:
    if os.path.exists(PROFILE_PATH):
        try:
            with open(PROFILE_PATH, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {
        "name": "Student", "cgpa": 8.0, "branch": "Computer Science",
        "year": 3, "domain_interest": "data analytics, software development"
    }


def save_profile(profile: dict):
    os.makedirs(os.path.dirname(PROFILE_PATH), exist_ok=True)
    with open(PROFILE_PATH, "w") as f:
        json.dump(profile, f, indent=2)


# ---------- Styling: professional, classic look ----------
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root { --bg-deep: #10131F; --bg-panel: #161A2C; --card-bg: #F8F6F1; --card-text: #1C1E2A; --gold: #B4924C; --navy: #1F2A44; --teal: #2B5F5A; --burgundy: #6B2E3A; --muted: #6B6F80; --sidebar-bg: #0D0F1A; }
.stApp { background: linear-gradient(180deg, #10131F 0%, #0C0E18 100%); }
[data-testid="stSidebar"] { background: var(--sidebar-bg); border-right: 1px solid #262B42; }
h1, h2, h3 { font-family: 'Playfair Display', serif !important; }
.hero-title { font-family: 'Playfair Display', serif; font-size: 40px; font-weight: 700; color: #F3F1EA; margin: 0; letter-spacing: 0.3px; }
.hero-sub { font-family: 'Inter', sans-serif; color: #9498AE; font-size: 15px; margin-top: 6px; letter-spacing: 0.2px; }
.hero-rule { border: none; border-top: 1px solid #2A2F48; margin: 18px 0 30px 0; }
.section-label { font-family: 'Playfair Display', serif; font-weight: 700; font-size: 22px; color: #F3F1EA; margin: 30px 0 16px 0; }
.card { border-radius: 10px; overflow: hidden; margin-bottom: 18px; box-shadow: 0 8px 24px rgba(0,0,0,0.35); background: var(--card-bg); border: 1px solid #E4DFD3; }
.card-body { padding: 22px 26px; position: relative; font-family: 'Inter', sans-serif; }
.card-body.expired { opacity: 0.6; }
.type-rule { height: 4px; width: 100%; }
.type-scholarship { background: var(--navy); }
.type-internship { background: var(--teal); }
.type-competition { background: var(--burgundy); }
.badge-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.pill { display: inline-block; padding: 3px 11px; border-radius: 4px; font-size: 10.5px; font-weight: 700; letter-spacing: 0.8px; margin-right: 8px; font-family: 'Inter', sans-serif; text-transform: uppercase; }
.pill-eligible { background: #E8F0E6; color: #2B5F3A; }
.pill-rejected { background: #F3E4E4; color: #6B2E2E; }
.pill-expired { background: #F6EEDD; color: #8A6A1F; }
.pill-type { background: #ECEAE2; color: var(--muted); }
.deadline-badge { font-family: 'Inter', sans-serif; font-weight: 700; font-size: 13px; padding: 5px 14px; border-radius: 999px; white-space: nowrap; }
.deadline-ok { background: #EFEAD9; color: #7A5E1E; }
.deadline-urgent { background: #F3E1DE; color: #8A3A2E; }
.deadline-none { background: #ECEAE2; color: var(--muted); }
.card-title { font-family: 'Playfair Display', serif; font-size: 22px; font-weight: 700; color: var(--card-text); margin: 4px 0 8px 0; line-height: 1.3; }
.card-meta { color: #4A4D5C; font-size: 13.5px; line-height: 1.8; font-family: 'Inter', sans-serif; }
.card-meta a { color: var(--gold); text-decoration: none; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-title">DeadlineGuard AI</div>
<div class="hero-sub">Your personalized, priority-ranked scholarship &amp; internship dashboard</div>
<hr class="hero-rule">
""", unsafe_allow_html=True)

saved = load_saved_profile()

if "resume_profile" not in st.session_state:
    st.session_state.resume_profile = None

with st.sidebar:
    st.header("Your Profile")

    with st.expander("📄 Upload resume to auto-fill (optional)"):
        resume_file = st.file_uploader("PDF or TXT", type=["pdf", "txt"], key="resume_upload")
        if resume_file is not None and st.button("Extract from resume"):
            with st.spinner("Reading your resume..."):
                if resume_file.type == "application/pdf":
                    import pdfplumber
                    with pdfplumber.open(resume_file) as pdf:
                        resume_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                else:
                    resume_text = resume_file.read().decode("utf-8", errors="ignore")

                from extract import extract_student_profile
                parsed = extract_student_profile(resume_text)
                if parsed:
                    st.session_state.resume_profile = parsed
                    st.success("Profile fields updated below — review before saving.")
                else:
                    st.error("Couldn't read details from that resume — try filling in manually.")

    rp = st.session_state.resume_profile or {}
    name = st.text_input("Name", value=rp.get("name") or saved["name"])
    cgpa = st.slider("CGPA", 0.0, 10.0, float(rp.get("cgpa") or saved["cgpa"]), 0.1)
    branch = st.text_input("Branch", value=rp.get("branch") or saved["branch"])
    default_year = rp.get("year") or saved["year"]
    year = st.selectbox("Year", [1, 2, 3, 4], index=[1, 2, 3, 4].index(default_year) if default_year in [1,2,3,4] else 2)
    domain_interest = st.text_area(
        "Interests / domain (helps relevance matching)",
        value=rp.get("domain_interest") or saved["domain_interest"]
    )
    remember_me = st.checkbox("💾 Remember my profile for next time", value=True)
    st.divider()
    run_match = st.button("🔍 Find My Matches", use_container_width=True, type="primary")

with st.expander("➕ Add new notices (paste text, or upload photos / emails)"):
    st.caption("Paste multiple notices at once by separating them with a line containing just `---`")
    bulk_text = st.text_area("Paste notice text here", height=150, key="bulk_text_input",
                               placeholder="Notice 1 text...\n---\nNotice 2 text...\n---\nNotice 3 text...")
    uploaded_images = st.file_uploader("Or upload photos of notices", type=["jpg", "jpeg", "png"],
                                         accept_multiple_files=True, key="bulk_images")
    uploaded_emails = st.file_uploader("Or upload email files (.eml)", type=["eml"],
                                         accept_multiple_files=True, key="bulk_emails")

    if st.button("Process & Add to Dashboard", type="primary"):
        from extract import extract_notice
        from run_extraction import save_to_db, eml_to_text
        from ocr import image_to_text
        import tempfile

        added_count = 0
        with st.spinner("Reading and extracting each notice — this runs the local AI, so it may take a bit..."):
            if bulk_text.strip():
                chunks = [c.strip() for c in bulk_text.split("---") if c.strip()]
                for i, chunk in enumerate(chunks):
                    data = extract_notice(chunk, source=f"pasted_{i+1}")
                    save_to_db(data)
                    added_count += 1

            for img_file in uploaded_images or []:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                    tmp.write(img_file.getvalue())
                    tmp_path = tmp.name
                text = image_to_text(tmp_path)
                os.unlink(tmp_path)
                if text:
                    data = extract_notice(text, source=img_file.name)
                    data["confidence_flag"] = "low"
                    save_to_db(data)
                    added_count += 1

            for eml_file in uploaded_emails or []:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".eml") as tmp:
                    tmp.write(eml_file.getvalue())
                    tmp_path = tmp.name
                text = eml_to_text(tmp_path)
                os.unlink(tmp_path)
                data = extract_notice(text, source=eml_file.name)
                save_to_db(data)
                added_count += 1

        if added_count > 0:
            st.success(f"Added {added_count} notice(s) to the dashboard. Click 'Find My Matches' to see them ranked.")
            st.session_state.results = None
            st.rerun()
        else:
            st.warning("No notices were added — paste some text or upload a file first.")

opportunities = get_opportunities()

if not opportunities:
    st.warning("No opportunities in the database yet. Run `python src/run_extraction.py` first.")
    st.stop()

if "results" not in st.session_state:
    st.session_state.results = None

if run_match:
    student = {"name": name, "cgpa": cgpa, "branch": branch, "year": year, "domain_interest": domain_interest}
    if remember_me:
        save_profile(student)
    with st.spinner("Matching you against all opportunities..."):
        st.session_state.results = match_student(student, opportunities)

if st.session_state.results is None:
    st.info("👈 Fill in your profile and click **Find My Matches** to see your ranked dashboard.")
else:
    results = st.session_state.results
    eligible = [r for r in results if r["eligible"]]
    rejected = [r for r in results if not r["eligible"]]

    col1, col2, col3 = st.columns(3)
    col1.metric("Eligible Opportunities", len(eligible))
    col2.metric("Total Checked", len(results))
    urgent_count = sum(1 for r in eligible if r["days_remaining"] is not None and 0 <= r["days_remaining"] <= 7)
    col3.metric("Closing Within 7 Days", urgent_count)

    st.markdown('<div class="section-label">Your Matches — Highest Priority First</div>', unsafe_allow_html=True)

    if not eligible:
        st.warning("No matches found — try adjusting your profile, or check back once more notices are added.")

    for r in eligible:
        opp_type = r['type'] if r['type'] in ("scholarship", "internship", "competition") else "scholarship"
        days = r["days_remaining"]
        is_expired = days is not None and days < 0

        if days is None:
            deadline_text, deadline_class = "DEADLINE NOT SPECIFIED", "deadline-none"
        elif days < 0:
            deadline_text, deadline_class = f"CLOSED {abs(days)} DAY{'S' if abs(days)!=1 else ''} AGO", "deadline-urgent"
        elif days == 0:
            deadline_text, deadline_class = "DUE TODAY", "deadline-urgent"
        elif days <= 7:
            deadline_text, deadline_class = f"{days} DAY{'S' if days!=1 else ''} LEFT", "deadline-urgent"
        else:
            deadline_text, deadline_class = f"{days} DAYS LEFT", "deadline-ok"

        # Built with str.join / single-line pieces on purpose — a blank
        # line anywhere inside this block (e.g. from an empty amount AND
        # empty link both landing on the same template line) breaks
        # Streamlit's markdown parser and leaks raw HTML as visible text.
        # Joining non-empty parts avoids that entirely, regardless of
        # which fields are missing.
        meta_parts = [f"Priority {r['priority_score']} &nbsp;·&nbsp; Relevance {r['relevance_score']}"]
        if r.get("amount"):
            meta_parts.append(f"💰 {clean_html_field(r['amount'])}")
        if r.get("apply_link"):
            meta_parts.append(f'<a href="{clean_html_field(r["apply_link"])}" target="_blank">Apply now →</a>')
        meta_html = " &nbsp;|&nbsp; ".join(meta_parts)

        expired_pill = ' <span class="pill pill-expired">EXPIRED</span>' if is_expired else ''
        body_class = "card-body expired" if is_expired else "card-body"
        safe_title_html = clean_html_field(r['title']) or "Untitled Opportunity"

        card_html = (
            f'<div class="card">'
            f'<div class="type-rule type-{opp_type}"></div>'
            f'<div class="{body_class}">'
            f'<div class="badge-row">'
            f'<div><span class="pill pill-eligible">ELIGIBLE</span><span class="pill pill-type">{opp_type}</span>{expired_pill}</div>'
            f'<div class="deadline-badge {deadline_class}">{deadline_text}</div>'
            f'</div>'
            f'<div class="card-title">{safe_title_html}</div>'
            f'<div class="card-meta">{meta_html}</div>'
            f'</div>'
            f'</div>'
        )
        st.markdown(card_html, unsafe_allow_html=True)

        safe_title = "".join(c if c.isalnum() else "_" for c in (r.get("title") or "alert"))[:40]
        image_path = os.path.join(os.path.dirname(__file__), "..", "outputs", "alerts", f"{safe_title}.png")

        img_col1, img_col2, img_col3 = st.columns([2, 1, 4])
        with img_col1:
            if st.button("🎨 Generate Alert Card", key=f"gen_{r['title']}"):
                with st.spinner("Generating image (first time may take a minute)..."):
                    from generate_alert import generate_alert_card
                    generate_alert_card(r)
                st.rerun()
        with img_col2:
            if st.button("🗑️ Delete", key=f"del_{r['id']}"):
                delete_opportunity(r['id'])
                st.session_state.results = None
                st.rerun()
        if os.path.exists(image_path):
            st.image(image_path, width=350, caption="Shareable alert card")

        st.write("")

    if rejected:
        with st.expander(f"Not eligible ({len(rejected)}) — click to see why"):
            for r in rejected:
                reason_html = clean_html_field(r['reason'])
                title_html = clean_html_field(r['title']) or "Untitled Opportunity"
                card_html = (
                    f'<div class="card">'
                    f'<div class="type-rule" style="background:#B9B4A4;"></div>'
                    f'<div class="card-body" style="opacity:0.75;">'
                    f'<span class="pill pill-rejected">REJECTED</span>'
                    f'<div class="card-title">{title_html}</div>'
                    f'<div class="card-meta">{reason_html}</div>'
                    f'</div>'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)
