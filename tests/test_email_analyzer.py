import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import email_analyzer as analyzer


VALID_ANALYSIS = {
    "summary": "A report is due Friday.",
    "action_items": ["Submit report"],
    "deadlines": ["Friday"],
    "priority": "High",
    "category": "Work",
    "suggested_reply": "Thank you for the update."
}


class SimulatedAPIError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"Simulated API error: {code}")


@pytest.fixture
def generate(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "primary-model")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "secondary-model")

    mock = Mock()

    monkeypatch.setattr(
        analyzer,
        "client",
        SimpleNamespace(
            models=SimpleNamespace(
                generate_content=mock
            )
        )
    )

    return mock


def valid_response():
    return SimpleNamespace(
        text=json.dumps(VALID_ANALYSIS)
    )


def test_primary_model_success(generate):
    generate.return_value = valid_response()

    result = analyzer.analyze_email("Report due Friday.")

    assert result["model"] == "primary-model"
    assert result["priority"] == "High"
    assert generate.call_count == 1


@pytest.mark.parametrize("status", [404, 429, 503, 504])
def test_secondary_model_failover(generate, status):
    generate.side_effect = [
        SimulatedAPIError(status),
        valid_response()
    ]

    result = analyzer.analyze_email("Report due Friday.")

    assert result["model"] == "secondary-model"
    assert generate.call_count == 2

    assert generate.call_args_list[0].kwargs["model"] == "primary-model"
    assert generate.call_args_list[1].kwargs["model"] == "secondary-model"


def test_invalid_json_failover(generate):
    generate.side_effect = [
        SimpleNamespace(text="Invalid JSON"),
        valid_response()
    ]

    result = analyzer.analyze_email("Test email.")

    assert result["model"] == "secondary-model"
    assert generate.call_count == 2


def test_invalid_schema_failover(generate):
    invalid = VALID_ANALYSIS.copy()
    invalid["priority"] = "Critical"

    generate.side_effect = [
        SimpleNamespace(text=json.dumps(invalid)),
        valid_response()
    ]

    result = analyzer.analyze_email("Test email.")

    assert result["model"] == "secondary-model"
    assert generate.call_count == 2


def test_empty_response_failover(generate):
    generate.side_effect = [
        SimpleNamespace(text=""),
        valid_response()
    ]

    result = analyzer.analyze_email("Test email.")

    assert result["model"] == "secondary-model"
    assert generate.call_count == 2


@pytest.mark.parametrize("status", [400, 401, 403])
def test_nonrecoverable_error(generate, status):
    generate.side_effect = SimulatedAPIError(status)

    with pytest.raises(SimulatedAPIError):
        analyzer.analyze_email("Test email.")

    assert generate.call_count == 1


def test_all_models_fail(generate):
    generate.side_effect = SimulatedAPIError(503)

    with pytest.raises(
        RuntimeError,
        match="All configured Gemini models failed"
    ):
        analyzer.analyze_email("Test email.")

    assert generate.call_count == 2


def test_empty_email(generate):
    with pytest.raises(ValueError):
        analyzer.analyze_email("   ")

    generate.assert_not_called()


def test_duplicate_models(generate, monkeypatch):
    monkeypatch.setenv(
        "GEMINI_FALLBACK_MODEL",
        "primary-model"
    )

    generate.side_effect = SimulatedAPIError(503)

    with pytest.raises(RuntimeError):
        analyzer.analyze_email("Test email.")

    assert generate.call_count == 1
