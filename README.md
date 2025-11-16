StudyMate - minimal scaffold

Files created:

- `app.py` - small Flask app to upload PDFs and trigger indexing
- `requirements.txt` - Python dependencies
- `static/` - css/js assets
- `templates/` - Jinja2 templates
- `utils/` - helper modules: `pdf_processor.py`, `embeddings.py`, `qa_engine.py`

How to set up (Windows PowerShell):

1. Create and activate a virtualenv (recommended):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Run the app for development:

```powershell
python app.py
```

Notes:
- The embedding code uses `sentence-transformers` if installed; otherwise a deterministic fallback is used.
- `pdf_processor.extract_text_from_pdf` uses PyPDF2; large PDFs may need extra handling.
