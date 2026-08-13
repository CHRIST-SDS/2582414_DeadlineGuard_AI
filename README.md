# DeadlineGuard AI 🎓

**An AI-powered auto-tracker for scholarship, internship, and competition
deadlines — built entirely with local, open-source AI models (no cloud APIs).**

---

## Problem Statement

University students miss scholarships, internships, and competitions not
because the opportunities don't exist, but because information about them
is scattered across notice boards, email circulars, WhatsApp groups, and
external portals — with no single place to check, and no way to quickly
tell whether they're actually eligible before spending time reading a full
notice.

At the same time, placement/scholarship cell staff spend real hours
manually re-typing and forwarding the same notices across multiple
channels — a repetitive, error-prone task.

**DeadlineGuard AI** solves this by automatically reading notices from
multiple sources, extracting structured details using a local LLM,
matching them against a student's eligibility, ranking them by priority
(fit + deadline urgency), and generating a shareable visual alert card for
each match — all running locally, with no cloud API dependency.

---

## Features

- 📥 **Multi-source ingestion** — plain text notices and scanned/photographed notices (via OCR)
- 🤖 **Local LLM extraction** — Ollama (`qwen2.5-coder:7b`) converts messy notice text into structured data (title, eligibility, deadline, amount, link)
- ✅ **Two-layer eligibility matching**
  - Hard filter: CGPA cutoff (binary pass/fail)
  - Soft matching: semantic similarity between student profile and opportunity, via sentence embeddings
- 📊 **Priority ranking** — combines relevance score with deadline urgency into a single ranked order
- 🎨 **Local image generation** — Stable Diffusion (SD-Turbo) generates a decorative background for each match; accurate details (title, deadline, amount) are overlaid with precise, non-AI text rendering (AI image models can't reliably render legible text, so this hybrid approach guarantees correctness)
- 🖥️ **Interactive dashboard** — Streamlit app with colorful priority-ranked cards, live countdown timers, and on-demand alert card generation

---

## Architecture

![Architecture Diagram](docs/architecture.png)

## Workflow

![Workflow Diagram](docs/workflow.png)

**Design note:** Stable Diffusion is unreliable at rendering legible text
(dates, names come out garbled). To guarantee accuracy for the data that
actually matters, the image pipeline splits the work: SD-Turbo generates
a decorative background matching the opportunity type, and the real
title/deadline/amount are drawn on top with plain code (Pillow) — using
AI where it adds value, and precise logic where correctness is required.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Local LLM | Ollama running `qwen2.5-coder:7b` |
| Local image generation | Stable Diffusion (`stabilityai/sd-turbo`) via `diffusers` |
| Semantic matching | `sentence-transformers` (`all-MiniLM-L6-v2`) |
| OCR | Tesseract via `pytesseract` |
| Database | SQLite |
| Dashboard | Streamlit |
| Language | Python 3.11+ |

**No cloud APIs are used anywhere in this project** — all AI inference runs
on the local machine.

---

## Installation & Usage

### Prerequisites
- Python 3.11 or later
- [Ollama](https://ollama.com) installed
- ~5GB free disk space (for local models)

### Setup

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd deadlineguard-ai

# 2. Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Pull the local LLM
ollama pull qwen2.5-coder:7b

# 5. Make sure Ollama is running
ollama serve
# (if it says the port is already in use, it's already running — that's fine)
```

### Running the pipeline

```bash
# Initialize the database
python src/db.py

# Add your notices as .txt files in data/sample_notices/, then:
python src/run_extraction.py

# Launch the dashboard
streamlit run app.py
```

The dashboard opens automatically at `http://localhost:8501`. Fill in a
student profile and click **Find My Matches** to see your priority-ranked
results. Click **Generate Alert Card** on any match to create its shareable
image (first generation downloads the SD-Turbo model, ~2GB, one-time only).

---

## Screenshots

See [`docs/screenshots/`](docs/screenshots/) for dashboard screenshots.

---

## Demo Video

See [`demo/demo.mp4`](demo/demo.mp4) for a full walkthrough.

---

## Project Structure

```
deadlineguard-ai/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── app.py                  # Entry point (launches src/app.py)
├── src/
│   ├── db.py                # Database schema
│   ├── extract.py           # Local LLM extraction
│   ├── ocr.py                # OCR for scanned/photo notices
│   ├── run_extraction.py    # Batch extraction runner
│   ├── match.py              # Eligibility matching + priority ranking
│   ├── generate_alert.py    # Local image generation (alert cards)
│   └── app.py                 # Streamlit dashboard
├── docs/
│   ├── architecture.png
│   ├── workflow.png
│   └── screenshots/
├── models/                  # (empty — models downloaded at runtime, see models/README.md)
├── data/
│   └── sample_notices/      # Real notice samples used for testing
├── outputs/
│   └── alerts/               # Generated alert card images
└── demo/
    └── demo.mp4
```

---

## Known Limitations

1. **Manual notice collection** — notices must be found and saved as `.txt` files by the user; there's no automatic email, WhatsApp, or website scraping yet.
2. **OCR implemented but not fully validated** — `src/ocr.py` and image-file support exist in the pipeline, but haven't yet been tested at scale on real notice-board photos.
3. **Limited input format** — extraction currently depends on reasonably well-formed text; very unusual formats may need prompt tuning.
4. **No automatic update detection** — changed deadlines or newly posted notices aren't detected automatically; re-running extraction is manual.
5. ~~Duplicate handling~~ — **fixed**: re-running extraction on the same source file now replaces the old entry rather than creating duplicates.
6. **Matching quality depends on extraction quality** — if a notice is extracted incorrectly or incompletely, downstream eligibility/ranking inherits that error. Confidence flagging mitigates but doesn't eliminate this.
7. **Local-only by design** — running entirely on one machine improves privacy and avoids API costs, but means no multi-device sync or cloud access.
8. ~~Student profile re-entry~~ — **fixed**: the dashboard now saves and reloads your profile automatically (see "Remember my profile" checkbox).
9. **No application status tracking** — the system shows what a student qualifies for, but doesn't yet track whether they've applied, been shortlisted, or rejected.
10. **Small proof-of-concept dataset** — 3 real notices demonstrate the workflow correctly, but a larger, more varied dataset would be needed to validate performance at real-world scale.

**The core limitation to highlight:** this system solves the *matching* problem well — but not yet the *notice collection* problem. Automating ingestion (web scraping, email parsing at scale) is the natural next phase of work.

---

## License

MIT — see [LICENSE](LICENSE).
