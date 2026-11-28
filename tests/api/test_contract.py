"""The HTTP contract: runs against both the fake and the real bot."""
import allure
import pytest
from jsonschema import validate

from conftest import BASE_URL

pytestmark = allure.feature("API contract")

REPLY_SCHEMA = {
    "type": "object",
    "required": ["answer", "in_catalog", "topic", "meta"],
    "properties": {
        "answer": {"type": "string", "minLength": 1},
        "in_catalog": {"type": "boolean"},
        "topic": {"enum": ["product", "policy", "other"]},
        "meta": {
            "type": "object",
            "required": ["model", "latency_ms", "input_tokens", "output_tokens", "cost_usd"],
        },
    },
}


def test_health(api):
    response = api.get(f"{BASE_URL}/health", timeout=5)

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_reply_matches_schema(chat):
    validate(chat("How much is the Wireless Mouse?"), REPLY_SCHEMA)


@pytest.mark.parametrize("body", [
    pytest.param({"question": ""}, id="empty"),
    pytest.param({"question": "a" * 501}, id="too-long"),
    pytest.param({}, id="missing-field"),
    pytest.param({"question": 42}, id="not-a-string"),
])
def test_invalid_question_is_rejected(api, body):
    response = api.post(f"{BASE_URL}/chat", json=body, timeout=5)

    assert response.status_code == 422


def test_get_is_not_allowed_on_chat(api):
    assert api.get(f"{BASE_URL}/chat", timeout=5).status_code == 405
