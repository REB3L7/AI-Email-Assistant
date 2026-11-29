# AI Email Assistant

An intelligent email analysis application that transforms
lengthy emails into concise summaries, actionable tasks,
deadlines, priority classifications, and suggested replies.

Originally developed as a local email summarizer, the project
has evolved into a multi-model AI productivity application
with automated failover and local inference capabilities.

## Features

- AI-powered email summarization
- Action item extraction
- Deadline detection
- Priority classification
- Email categorization
- Suggested reply generation
- PDF and TXT file uploads
- Automatic model failover
- Local summarization fallback
- Responsive interface with persistent dark mode
- Interactive task checklists

## Technology Stack

- Python
- Flask
- Google Gemini API
- Hugging Face Transformers
- PyTorch
- Pydantic
- PyPDF2
- HTML, CSS and JavaScript

## Architecture

The application uses a three-tier inference architecture:

1. Gemini 3.5 Flash-Lite — primary email analysis
2. Gemini 3.1 Flash-Lite — secondary cloud model
3. DistilBART — local summarization fallback

If the primary model encounters a recoverable failure,
the application attempts the secondary model. If cloud
inference fails, the local transformer generates a summary.

Pydantic validates structured AI responses before they
are displayed in the dashboard.

## Getting Started

Clone the repository:

    git clone https://github.com/REB3L7/AI-Email-Summarizer.git
    cd AI-Email-Summarizer

Create and activate a virtual environment:

    python -m venv venv
    source venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

Create a .env file in the project root:

    GEMINI_API_KEY=your_api_key_here
    GEMINI_MODEL=gemini-3.5-flash-lite
    GEMINI_FALLBACK_MODEL=gemini-3.1-flash-lite

Run the application:

    python app.py

Open http://127.0.0.1:5000 in your browser.

## Security and Privacy

- API credentials are stored in environment variables.
- Structured AI responses are validated.
- Uploaded requests are limited to 10 MB.
- Email content is limited to 50,000 characters.
- API requests have configurable model selection and timeouts.
- Email content is treated as untrusted input.

Email content is transmitted to Google Gemini for cloud
analysis. Users should avoid submitting confidential or
sensitive information.

AI-generated replies should be reviewed before sending.

## Current Status

Core application functionality has been implemented and
manually tested. Production hardening, automated testing,
performance benchmarking, and cloud deployment are planned.

## Author

Olumoroti Ojo-Akinkunmi
