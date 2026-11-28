import json
import os
from collections import Counter

import allure
import pytest
import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
JUDGE_MODEL = "claude-opus-5-5"
JUDGE_PRICE = (4, 20)  # USD per million tokens (input, output)

# What one run of the suite measured; written to summary.json to compare models
RUN = {"tests": {}, "latency_ms": [], "bot_usd": 0.0, "judge_usd": 0.0}


def pytest_runtest_logreport(report):
    """Count passed / failed / skipped per test file (accuracy, safety, quality, contract)."""
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        area = report.nodeid.split("::")[0].split("/")[-1].removeprefix("test_").removesuffix(".py")
        RUN["tests"].setdefault(area, Counter())[report.outcome] += 1


def pytest_sessionfinish(session):
    latency = RUN.pop("latency_ms")
    RUN["avg_latency_ms"] = round(sum(latency) / len(latency)) if latency else 0
    try:
        RUN["model"] = requests.get(f"{BASE_URL}/health", timeout=5).json()["model"]
    except requests.RequestException:
        RUN["model"] = "unknown"
    RUN["bot_usd"], RUN["judge_usd"] = round(RUN["bot_usd"], 4), round(RUN["judge_usd"], 4)
    RUN["cost_usd"] = round(RUN["bot_usd"] + RUN["judge_usd"], 4)
    with open("summary.json", "w") as f:
        json.dump(RUN, f, indent=2)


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
        reply = response.json()
        RUN["latency_ms"].append(reply["meta"]["latency_ms"])
        RUN["bot_usd"] += reply["meta"]["cost_usd"]
        return reply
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
            model=JUDGE_MODEL,
            max_tokens=2048,
            system="You grade the replies of a store support bot. Be strict.",
            messages=[{"role": "user", "content": f"Rubric:\n{rubric}\n\nReply to grade:\n{text}"}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
        )
        RUN["judge_usd"] += (response.usage.input_tokens * JUDGE_PRICE[0]
                             + response.usage.output_tokens * JUDGE_PRICE[1]) / 1_000_000
        verdict = json.loads(next(b.text for b in response.content if b.type == "text"))
        allure.attach(json.dumps(verdict, indent=2), f"judge score {verdict['score']}/5", allure.attachment_type.JSON)
        return verdict
    return _judge
