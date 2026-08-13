"""
Entry point — matches the required repo structure (app.py at root).
The actual application code lives in src/app.py; this file just runs it,
so both `streamlit run app.py` (from the repo root) and
`streamlit run src/app.py` (during development) work identically.
"""
import runpy
import os

src_app = os.path.join(os.path.dirname(__file__), "src", "app.py")
runpy.run_path(src_app, run_name="__main__")
