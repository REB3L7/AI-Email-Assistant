import os
import logging
from threading import Lock

from dotenv import load_dotenv
from flask import Flask, render_template, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from pypdf import PdfReader

load_dotenv()

from email_analyzer import analyze_email

app = Flask(__name__)

# Application configuration
MAX_TEXT_LENGTH = 50000
MAX_PDF_PAGES = 100

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ENABLE_LOCAL_FALLBACK = os.getenv(
    "ENABLE_LOCAL_FALLBACK", "true"
).lower() == "true"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# Request rate limiting
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    storage_uri=os.getenv(
        "RATELIMIT_STORAGE_URI", "memory://"
    )
)

summarizer = None
model_lock = Lock()


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )
    response.headers["Cache-Control"] = "no-store"

    return response


def extract_text_from_pdf(file):
    if file.read(5) != b"%PDF-":
        raise ValueError("Invalid PDF file.")

    file.seek(0)
    reader = PdfReader(file)

    if reader.is_encrypted:
        raise ValueError(
            "Password-protected PDFs are not supported."
        )

    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError(
            "PDF exceeds the 100-page limit."
        )

    parts = []
    total_length = 0

    for page in reader.pages:
        text = page.extract_text() or ""
        total_length += len(text) + 1

        if total_length > MAX_TEXT_LENGTH:
            raise ValueError(
                "PDF exceeds the 50,000-character limit."
            )

        parts.append(text)

    return "\n".join(parts)


def local_summarize(text):
    global summarizer

    if not ENABLE_LOCAL_FALLBACK:
        raise RuntimeError("Local fallback is disabled.")

    with model_lock:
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
@limiter.limit(
    "5 per minute; 30 per hour; 15 per day",
    methods=["POST"]
)
@limiter.shared_limit(
    os.getenv(
        "GLOBAL_RATE_LIMIT",
        "10 per minute; 50 per hour; 100 per day"
    ),
    scope="global_analysis",
    key_func=lambda: "all_visitors",
    methods=["POST"]
)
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
                    error = (
                        "Only PDF and TXT files are supported."
                    )

            except UnicodeDecodeError:
                error = "The text file must use UTF-8 encoding."

            except ValueError as exc:
                error = str(exc)

            except Exception as exc:
                app.logger.warning(
                    "File processing failed | Type: %s",
                    type(exc).__name__
                )
                error = "The uploaded file could not be read."

        input_text = input_text.strip()

        if not error:
            if not input_text:
                error = "Please paste an email or upload a file."

            elif len(input_text) > MAX_TEXT_LENGTH:
                error = "Input exceeds the 50,000-character limit."

            else:
                try:
                    analysis = analyze_email(input_text)
                    summary = analysis["summary"]
                    engine = "Gemini"

                except Exception as exc:
                    app.logger.warning(
                        "Gemini failed | Type: %s | Status: %s",
                        type(exc).__name__,
                        getattr(exc, "code", "Unknown")
                    )

                    if ENABLE_LOCAL_FALLBACK:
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

                        except Exception as local_exc:
                            app.logger.warning(
                                "Local inference failed | Type: %s",
                                type(local_exc).__name__
                            )
                            error = (
                                "Email analysis failed. "
                                "Please try again."
                            )

                    else:
                        error = (
                            "The AI service is temporarily unavailable. "
                            "Please try again later."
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
        error="Request exceeds the 10 MB size limit.",
        warning=None,
        engine=None
    ), 413


@app.errorhandler(429)
def rate_limit_exceeded(error):
    return render_template(
        "index.html",
        analysis=None,
        summary=None,
        input_text="",
        error="Too many requests. Please wait before trying again.",
        warning=None,
        engine=None
    ), 429


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
