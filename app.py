from flask import Flask, render_template, request
from PyPDF2 import PdfReader
from email_analyzer import analyze_email
import os

app = Flask(__name__)

# Maximum upload size: 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# Load local model only when needed
summarizer = None


def extract_text_from_pdf(file):
    reader = PdfReader(file)

    return "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def local_summarize(text):
    global summarizer

    if summarizer is None:
        from transformers import pipeline

        summarizer = pipeline(
            "summarization",
            model="sshleifer/distilbart-cnn-12-6"
        )

    result = summarizer(
        text,
        max_length=130,
        min_length=10,
        do_sample=False,
        truncation=True
    )

    return result[0]["summary_text"]


@app.route("/", methods=["GET", "POST"])
def index():
    analysis = None
    summary = None
    input_text = ""
    error = None
    warning = None
    engine = None

    if request.method == "POST":
        input_text = request.form.get(
            "email_text", ""
        ).strip()

        uploaded = request.files.get("file")

        if uploaded and uploaded.filename:
            suffix = os.path.splitext(
                uploaded.filename
            )[1].lower()

            try:
                if suffix == ".pdf":
                    input_text = extract_text_from_pdf(
                        uploaded.stream
                    )

                elif suffix == ".txt":
                    input_text = uploaded.read().decode(
                        "utf-8"
                    )

                else:
                    error = "Only PDF and TXT files are supported."

            except Exception:
                error = "The uploaded file could not be read."

        input_text = input_text.strip()

        if not error:
            if not input_text:
                error = "Please paste an email or upload a file."

            elif len(input_text) > 50000:
                error = "Input exceeds the 50,000-character limit."

            else:
                try:
                    analysis = analyze_email(input_text)
                    summary = analysis["summary"]
                    engine = "Gemini"

                except Exception as exc:
                    app.logger.warning(
                        "Gemini analysis failed | Type: %s | Status: %s | Message: %s",
                        type(exc).__name__,
                        getattr(exc, "code", "Unknown"),
                        getattr(exc, "message", "No details available")
)

                    try:
                        summary = local_summarize(input_text)
                        engine = "Hugging Face"

                        analysis = {
                            "summary": summary,
                            "action_items": [],
                            "deadlines": [],
                            "priority": "Unavailable",
                            "category": "Unavailable",
                            "suggested_reply": "Unavailable"
                        }

                        warning = (
                            "Gemini is unavailable. "
                            "A local summary was generated instead. "
                            "Additional analysis is unavailable."
                        )

                    except Exception:
                        error = (
                            "Email analysis failed. "
                            "Please try again."
                        )

    return render_template(
        "index.html",
        analysis=analysis,
        summary=summary,
        input_text=input_text,
        error=error,
        warning=warning,
        engine=engine
    )


@app.errorhandler(413)
def file_too_large(error):
    return render_template(
        "index.html",
        analysis=None,
        summary=None,
        input_text="",
        error="File exceeds the 10 MB upload limit.",
        warning=None,
        engine=None
    ), 413


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
