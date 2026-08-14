"""
DeadlineGuard AI — Student Dashboard

Colorful, priority-ranked view of matched opportunities for a student.
Cards are sorted highest-priority first (best fit + closest deadline),
each showing a live countdown and an eligibility badge.

Run with:
    streamlit run src/app.py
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
    from any AI-extracted text before it goes into an HTML card. Without
    this, a notice whose title contains embedded blank lines or literal
    HTML-like text can break Streamlit's markdown parser or get
    interpreted as real HTML tags, corrupting the card layout (this
    happened with a couple of bulk-pasted notices)."""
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
    """Loads the last-saved profile, if one exists. Returns sensible
    defaults otherwise, so first-time use works with no extra steps."""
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

# ---------- Styling ----------
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root { --bg-deep: #12142B; --surface: #1C2044; --surface-hi: #262B54; --gold: #F2B84B; --coral: #F96167; --teal: #2DD4BF; --indigo: #7C7FF2; --text-hi: #F3F4FC; --text-mid: #A6ACD4; }
.stApp { background: radial-gradient(circle at 15% 0%, #1A1E42 0%, var(--bg-deep) 55%); }
[data-testid="stSidebar"] { background: #161933; border-right: 1px solid #2A2E5A; }
h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; }
.hero-eyebrow { font-family: 'Space Grotesk', sans-serif; font-size: 12px; letter-spacing: 3px; font-weight: 700; color: var(--gold); text-transform: uppercase; margin-bottom: 2px; }
.hero-title { font-family: 'Space Grotesk', sans-serif; font-size: 38px; font-weight: 700; color: var(--text-hi); margin: 0; }
.hero-sub { font-family: 'Inter', sans-serif; color: var(--text-mid); font-size: 15px; margin-top: 4px; }
.section-label { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 20px; color: var(--text-hi); margin: 28px 0 14px 0; }
.ticket { display: flex; border-radius: 18px; overflow: hidden; margin-bottom: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.4); border: 1px solid #2E3363; }
.ticket-main { flex: 1; background: var(--surface); padding: 22px 26px; font-family: 'Inter', sans-serif; position: relative; }
.ticket-main.expired { opacity: 0.55; }
.type-bar { position: absolute; left: 0; top: 0; bottom: 0; width: 6px; }
.type-scholarship { background: var(--indigo); }
.type-internship { background: var(--teal); }
.type-competition { background: var(--coral); }
.pill { display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; margin-right: 8px; font-family: 'Inter', sans-serif; }
.pill-eligible { background: rgba(45, 212, 191, 0.18); color: var(--teal); border: 1px solid var(--teal); }
.pill-rejected { background: rgba(249, 97, 103, 0.18); color: var(--coral); border: 1px solid var(--coral); }
.pill-expired { background: rgba(242, 184, 75, 0.18); color: var(--gold); border: 1px solid var(--gold); }
.pill-type { background: var(--surface-hi); color: var(--text-mid); }
.ticket-title { font-family: 'Space Grotesk', sans-serif; font-size: 21px; font-weight: 700; color: var(--text-hi); margin: 10px 0 6px 0; }
.ticket-meta { color: var(--text-mid); font-size: 13px; line-height: 1.7; }
.ticket-meta a { color: var(--gold); text-decoration: none; font-weight: 600; }
.ticket-stub { width: 168px; flex-shrink: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; background: linear-gradient(160deg, var(--surface-hi), var(--surface)); position: relative; border-left: 2px dashed #3A3F70; }
.ticket-stub::before, .ticket-stub::after { content: ''; position: absolute; left: -10px; width: 20px; height: 20px; border-radius: 50%; background: var(--bg-deep); }
.ticket-stub::before { top: -10px; }
.ticket-stub::after { bottom: -10px; }
.stub-label { font-family: 'Inter', sans-serif; font-size: 10px; letter-spacing: 1.5px; color: var(--text-mid); text-transform: uppercase; margin-bottom: 6px; }
.stub-value { font-family: 'Space Grotesk', sans-serif; font-size: 30px; font-weight: 700; color: var(--text-hi); line-height: 1; }
.stub-value.urgent { color: var(--coral); }
.stub-value.ok { color: var(--gold); }
.stub-unit { font-family: 'Inter', sans-serif; font-size: 12px; color: var(--text-mid); margin-top: 4px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-eyebrow">Local AI · No Cloud APIs</div>
<div class="hero-title">🎓 DeadlineGuard AI</div>
<div class="hero-sub">Your personalized, priority-ranked scholarship & internship dashboard</div>
""", unsafe_allow_html=True)
st.write("")

# ---------- Student profile input (sidebar) ----------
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

    # Resume-parsed values take priority over saved ones, but only for
    # this session — nothing is auto-saved without you clicking
    # "Find My Matches" with Remember Me checked.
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

# ---------- Add new notices directly from the dashboard ----------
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
            # Pasted text notices, split on --- separator lines
            if bulk_text.strip():
                chunks = [c.strip() for c in bulk_text.split("---") if c.strip()]
                for i, chunk in enumerate(chunks):
                    data = extract_notice(chunk, source=f"pasted_{i+1}")
                    save_to_db(data)
                    added_count += 1

            # Uploaded images, via OCR first
            for img_file in uploaded_images or []:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                    tmp.write(img_file.getvalue())
                    tmp_path = tmp.name
                text = image_to_text(tmp_path)
                os.unlink(tmp_path)
                if text:
                    data = extract_notice(text, source=img_file.name)
                    data["confidence_flag"] = "low"  # image-sourced, always flagged
                    save_to_db(data)
                    added_count += 1

            # Uploaded email files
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
            st.session_state.results = None  # force re-matching with new data
            st.rerun()
        else:
            st.warning("No notices were added — paste some text or upload a file first.")



# ---------- Load opportunities ----------
opportunities = get_opportunities()

if not opportunities:
    st.warning("No opportunities in the database yet. Run `python src/run_extraction.py` first.")
    st.stop()

if "results" not in st.session_state:
    st.session_state.results = None

if run_match:
    student = {
        "name": name, "cgpa": cgpa, "branch": branch,
        "year": year, "domain_interest": domain_interest
    }
    if remember_me:
        save_profile(student)
    with st.spinner("Matching you against all opportunities..."):
        st.session_state.results = match_student(student, opportunities)

# ---------- Display ----------
if st.session_state.results is None:
    st.info("👈 Fill in your profile and click **Find My Matches** to see your ranked dashboard.")
else:
    results = st.session_state.results
    eligible = [r for r in results if r["eligible"]]
    rejected = [r for r in results if not r["eligible"]]

    col1, col2, col3 = st.columns(3)
    col1.metric("Eligible Opportunities", len(eligible))
    col2.metric("Total Checked", len(results))
    urgent_count = sum(1 for r in eligible if r["days_remaining"] is not None and r["days_remaining"] <= 7)
    col3.metric("Closing Within 7 Days", urgent_count)

    st.markdown('<div class="section-label">✅ Your Matches — Highest Priority First</div>', unsafe_allow_html=True)

    if not eligible:
        st.warning("No matches found — try adjusting your profile, or check back once more notices are added.")

    for r in eligible:
        opp_type = r['type'] if r['type'] in ("scholarship", "internship", "competition") else "scholarship"
        days = r["days_remaining"]
        is_expired = days is not None and days < 0

        # Stub content — the "gate info" of the ticket
        if days is None:
            stub_label, stub_value, stub_unit, stub_class = "Deadline", "\u2014", "not specified", ""
        elif days < 0:
            stub_label, stub_value, stub_unit, stub_class = "Closed", str(abs(days)), f'day{"s" if abs(days)!=1 else ""} ago', "urgent"
        elif days == 0:
            stub_label, stub_value, stub_unit, stub_class = "Closes", "TODAY", "last day!", "urgent"
        elif days <= 7:
            stub_label, stub_value, stub_unit, stub_class = "Closes in", str(days), f'day{"s" if days!=1 else ""}', "urgent"
        else:
            stub_label, stub_value, stub_unit, stub_class = "Closes in", str(days), "days", "ok"

        amount_line = f"💰 {clean_html_field(r['amount'])}<br>" if r.get("amount") else ""
        link_line = f'<a href="{clean_html_field(r["apply_link"])}" target="_blank">Apply now →</a>' if r.get("apply_link") else ""
        expired_pill = ' <span class="pill pill-expired">EXPIRED</span>' if is_expired else ''
        main_class = "ticket-main expired" if is_expired else "ticket-main"
        safe_title_html = clean_html_field(r['title']) or "Untitled Opportunity"

        st.markdown(f"""
        <div class="ticket">
            <div class="{main_class}">
                <div class="type-bar type-{opp_type}"></div>
                <span class="pill pill-eligible">ELIGIBLE</span><span class="pill pill-type">{opp_type.upper()}</span>{expired_pill}
                <div class="ticket-title">{safe_title_html}</div>
                <div class="ticket-meta">
                    Priority {r['priority_score']} · Relevance {r['relevance_score']}<br>
                    {amount_line}{link_line}
                </div>
            </div>
            <div class="ticket-stub">
                <div class="stub-label">{stub_label}</div>
                <div class="stub-value {stub_class}">{stub_value}</div>
                <div class="stub-unit">{stub_unit}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Alert card image — generated on demand (not automatically for
        # every card, since each takes ~10-60s on CPU). If one was
        # already generated earlier this session, show it directly.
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

        st.write("")  # small spacing before next card

    if rejected:
        with st.expander(f"❌ Not eligible ({len(rejected)}) — click to see why"):
            for r in rejected:
                st.markdown(f"""
                <div class="ticket">
                    <div class="ticket-main" style="opacity:0.7;">
                        <div class="type-bar" style="background:#4A4E7A;"></div>
                        <span class="pill pill-rejected">REJECTED</span>
                        <div class="ticket-title">{r['title']}</div>
                        <div class="ticket-meta">{r['reason']}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
