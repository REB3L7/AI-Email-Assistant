# AI Email Assistant

[![Continuous Integration](https://github.com/REB3L7/AI-Email-Assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/REB3L7/AI-Email-Assistant/actions/workflows/ci.yml)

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
- pypdf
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

    git clone https://github.com/REB3L7/AI-Email-Assistant.git
    cd AI-Email-Assistant

Create and activate a virtual environment:

    python -m venv venv
    source venv/bin/activate

Install dependencies:

    pip install -r requirements-local.txt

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

## Reliability and Security

The application implements several defensive controls:

- Rate limiting: 5 analysis requests per minute and
  30 requests per hour per client IP.
- Maximum request size of 10 MB.
- Maximum input length of 50,000 characters.
- PDF signature validation and a 100-page limit.
- Rejection of encrypted PDFs and invalid text encoding.
- HTTP security headers and no-store cache directives.
- Environment-based configuration.
- Configurable local inference fallback.
- Structured response validation using Pydantic.
- Error logging without intentionally logging email content.

## Automated Testing

The project includes 28 automated test cases covering
application functionality, security controls, input validation,
file processing, and AI model failure handling.

### Verified Results

| Metric | Result |
|---|---|
| Automated tests | 28 |
| Passing tests | 28 |
| Test pass rate | 100% |
| Test execution time | 0.56 seconds |
| Known dependency vulnerabilities detected | 0 |

Results recorded on December 6, 2026, using Python 3.14.7
on macOS.

AI responses are mocked during automated testing to ensure
repeatability without consuming external API quota.
Test execution time does not represent live AI inference latency.

### Running Tests

    pip install -r requirements-dev.txt
    python -m pytest tests/ -v

### Dependency Security Audit

    python -m pip_audit

## Installation Profiles

| File | Purpose |
|---|---|
| requirements.txt | Lightweight cloud deployment |
| requirements-local.txt | Full local inference support |
| requirements-dev.txt | Development and testing |

For lightweight cloud deployments, configure:

    ENABLE_LOCAL_FALLBACK=false

For local development with Hugging Face inference, configure:

    ENABLE_LOCAL_FALLBACK=true

The current in-memory rate limiter is intended for local
development and requires shared storage and appropriate
proxy configuration for multi-worker production deployment.

## Performance Benchmarks

Live inference benchmarks were conducted on December 6, 2026,
using Gemini 3.5 Flash-Lite.

The benchmark consisted of 15 live analysis requests across
three synthetic email lengths, with five requests per category
and a five-second delay between requests.

### Overall Results

| Metric | Result |
|---|---|
| Total requests | 15 |
| Successful requests | 15 |
| Success rate | 100% |
| Average inference latency | 1.21s |
| Median inference latency | 1.18s |
| P95 inference latency | 1.60s |
| Fastest response | 0.93s |
| Slowest response | 1.60s |
| Structured response completeness | 100% |
| Primary model utilization | 100% |

### Performance by Input Length

| Email length | Average latency | Successful requests |
|---|---|---|
| Short | 1.05s | 5/5 |
| Medium | 1.18s | 5/5 |
| Long | 1.41s | 5/5 |

### Reproducing the Benchmark

    python -m benchmarks.benchmark

Benchmark results are exported to benchmarks/results.csv.

These results represent a preliminary sequential inference
benchmark, not a concurrent load test or production SLA.
Response completeness measures required field presence,
not semantic accuracy. Results may vary depending on
network conditions, API availability, and model quotas.

### Public Deployment Protection

The public deployment includes additional abuse protection:

- Per-IP limits: 5 requests/minute, 30/hour, 15/day.
- Global limits: 10 requests/minute, 50/hour, 100/day.
- Configurable global limits through GLOBAL_RATE_LIMIT.
- Cloud-only inference to minimize hosting resource usage.

The automated test suite now includes 29 tests, including
verification of global rate limiting across distinct IPs.

Rate limits use in-memory storage and reset on server
restart. They are not guaranteed API spending caps.
