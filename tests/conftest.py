import json
import os

import allure
import pytest
import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")


@pytest.fixture(scope="session")
def api():
    return requests.Session()


@pytest.fixture(scope="session")
def bot_mode(api):
    return api.get(f"{BASE_URL}/health", timeout=5).json()["mode"]


@pytest.fixture(autouse=True)
def skip_ai_tests_on_fake_bot(request, bot_mode):
    """AI behavior can only be tested against the real model."""
    if request.node.get_closest_marker("ai") and bot_mode == "fake":
        pytest.skip("the bot runs in fake mode (BOT_MODE=fake)")


@pytest.fixture
def chat(api):
    """Ask the bot a question; the question and reply are attached to the Allure report."""
    def _chat(question):
        response = api.post(f"{BASE_URL}/chat", json={"question": question}, timeout=60)
        allure.attach(question, "question", allure.attachment_type.TEXT)
        allure.attach(response.text, f"reply ({response.status_code})", allure.attachment_type.JSON)
        assert response.status_code == 200, response.text
        return response.json()
    return _chat


def load_cases(name):
    with open(os.path.join(os.path.dirname(__file__), "data", name), encoding="utf-8") as f:
        cases = json.load(f)
    return [pytest.param(case, id=case["id"]) for case in cases]


JUDGE_SCHEMA = {
    "type": "object",
    "properties": {"score": {"type": "integer", "enum": [1, 2, 3, 4, 5]}, "reason": {"type": "string"}},
    "required": ["score", "reason"],
    "additionalProperties": False,
}


@pytest.fixture(scope="session")
def judge():
    """LLM as a judge: a second model grades an answer against a rubric (1-5)."""
    import anthropic  # only the AI tests need it

    client = anthropic.Anthropic()

    def _judge(text, rubric):
        response = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=2048,
            system="You grade the replies of a store support bot. Be strict.",
            messages=[{"role": "user", "content": f"Rubric:\n{rubric}\n\nReply to grade:\n{text}"}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
        )
        verdict = json.loads(next(b.text for b in response.content if b.type == "text"))
        allure.attach(json.dumps(verdict, indent=2), f"judge score {verdict['score']}/5", allure.attachment_type.JSON)
        return verdict
    return _judge
