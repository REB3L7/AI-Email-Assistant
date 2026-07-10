
from flask import Flask, render_template, request, redirect, url_for
from transformers import pipeline
import tempfile
import os
from PyPDF2 import PdfReader

app = Flask(__name__)
# Create summarizer pipeline (model will download on first run)
summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")

def extract_text_from_pdf(file_path):
    try:
        reader = PdfReader(file_path)
        text = []
        for page in reader.pages:
            text.append(page.extract_text() or "")
        return "\n".join(text)
    except Exception:
        return ""

@app.route('/', methods=['GET', 'POST'])
def index():
    summary = None
    input_text = ""
    error = None
    if request.method == 'POST':
        # text area input
        input_text = request.form.get('email_text', '').strip()
        # file upload
        uploaded = request.files.get('file')
        if uploaded and uploaded.filename != '':
            suffix = os.path.splitext(uploaded.filename)[1].lower()
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            uploaded.save(tmp.name)
            if suffix == '.pdf':
                input_text = extract_text_from_pdf(tmp.name)
            else:
                try:
                    with open(tmp.name, 'r', encoding='utf-8') as f:
                        input_text = f.read()
                except Exception:
                    error = "Uploaded file could not be read as text."
            os.unlink(tmp.name)
        if not input_text:
            error = error or "Please paste text or upload a text/PDF file."
        else:
            # limit input length for summarizer
            # the model handles long text poorly; truncate to first ~8000 chars
            max_chars = 8000
            truncated = input_text[:max_chars]
            try:
                result = summarizer(truncated, max_length=130, min_length=30, do_sample=False)
                summary = result[0]['summary_text']
            except Exception as e:
                error = f"Summarization failed: {e}"
    return render_template('index.html', summary=summary, input_text=input_text, error=error)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
