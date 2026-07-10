
AI Email Summarizer (Local)
--------------------------------
This is a local Flask web app that summarizes pasted text or uploaded PDF/TXT files using Hugging Face Transformers.

Setup (macOS / Linux):
1. Open the folder in VS Code.
2. Create and activate a virtual environment:
   python3 -m venv venv
   source venv/bin/activate
3. Install requirements:
   pip install -r requirements.txt
4. Run the app:
   python app.py
5. Open http://127.0.0.1:5000 in your browser.

Notes:
- On first run the transformers model will download (100-300MB). Keep internet enabled for the initial run.
- If you want a smaller download, the project already uses 'sshleifer/distilbart-cnn-12-6' as the default model.
