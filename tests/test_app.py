import io

import pytest
from pypdf import PdfWriter

import app as application


MOCK_ANALYSIS = {
    "summary": "A project update requiring action.",
    "action_items": ["Submit the report"],
    "deadlines": ["Friday"],
    "priority": "High",
    "category": "Work",
    "suggested_reply": "Thank you for the update.",
    "model": "test-model"
}


@pytest.fixture
def client(monkeypatch):
    application.app.config.update(TESTING=True)

    application.limiter.reset()

    monkeypatch.setattr(
        application,
        "analyze_email",
        lambda text: MOCK_ANALYSIS.copy()
    )

    with application.app.test_client() as client:
        yield client

    application.limiter.reset()


def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200


def test_successful_analysis(client):
    response = client.post("/", data={
        "email_text": "Please submit the report by Friday."
    })

    assert response.status_code == 200
    assert b"A project update requiring action." in response.data
    assert b"Submit the report" in response.data


def test_empty_input(client):
    response = client.post("/", data={
        "email_text": ""
    })

    assert b"Please paste an email or upload a file." in response.data


def test_character_limit(client):
    response = client.post("/", data={
        "email_text": "a" * 50001
    })

    assert b"50,000-character limit" in response.data


def test_txt_upload(client):
    response = client.post("/", data={
        "file": (
            io.BytesIO(b"Submit the report by Friday."),
            "email.txt"
        )
    })

    assert response.status_code == 200
    assert b"A project update requiring action." in response.data


def test_unsupported_file(client):
    response = client.post("/", data={
        "file": (
            io.BytesIO(b"invalid content"),
            "email.exe"
        )
    })

    assert b"Only PDF and TXT files are supported." in response.data


def test_invalid_pdf(client):
    response = client.post("/", data={
        "file": (
            io.BytesIO(b"not a PDF"),
            "email.pdf"
        )
    })

    assert b"Invalid PDF file." in response.data


def test_blank_pdf(client):
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)

    buffer = io.BytesIO()
    writer.write(buffer)
    buffer.seek(0)

    response = client.post("/", data={
        "file": (buffer, "blank.pdf")
    })

    assert b"Please paste an email or upload a file." in response.data


def test_invalid_txt_encoding(client):
    response = client.post("/", data={
        "file": (
            io.BytesIO(b"\xff\xfe\xff"),
            "email.txt"
        )
    })

    assert b"The text file must use UTF-8 encoding." in response.data


def test_oversized_upload(client):
    response = client.post("/", data={
        "file": (
            io.BytesIO(b"a" * (11 * 1024 * 1024)),
            "large.txt"
        )
    })

    assert response.status_code == 413


def test_security_headers(client):
    response = client.get("/")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"


def test_rate_limiting(client):
    for _ in range(5):
        response = client.post("/", data={
            "email_text": "Test email."
        })

        assert response.status_code == 200

    response = client.post("/", data={
        "email_text": "Another test email."
    })

    assert response.status_code == 429
    assert b"Too many requests" in response.data


def test_local_fallback(client, monkeypatch):
    def fail(text):
        raise RuntimeError("Simulated Gemini failure")

    monkeypatch.setattr(application, "analyze_email", fail)
    monkeypatch.setattr(application, "ENABLE_LOCAL_FALLBACK", True)

    monkeypatch.setattr(
        application,
        "local_summarize",
        lambda text: "Local fallback summary."
    )

    response = client.post("/", data={
        "email_text": "Test fallback."
    })

    assert response.status_code == 200
    assert b"Local fallback summary." in response.data
    assert b"Hugging Face" in response.data


def test_cloud_only_failure(client, monkeypatch):
    def fail(text):
        raise RuntimeError("Simulated Gemini failure")

    monkeypatch.setattr(application, "analyze_email", fail)
    monkeypatch.setattr(application, "ENABLE_LOCAL_FALLBACK", False)

    response = client.post("/", data={
        "email_text": "Test cloud failure."
    })

    assert b"The AI service is temporarily unavailable." in response.data


def test_global_rate_limiting(client):
    for i in range(10):
        response = client.post(
            "/",
            data={"email_text": "Test global limit."},
            environ_overrides={
                "REMOTE_ADDR": f"192.0.2.{i + 1}"
            }
        )

        assert response.status_code == 200

    response = client.post(
        "/",
        data={"email_text": "Another request."},
        environ_overrides={
            "REMOTE_ADDR": "192.0.2.100"
        }
    )

    assert response.status_code == 429
    assert b"Too many requests" in response.data
