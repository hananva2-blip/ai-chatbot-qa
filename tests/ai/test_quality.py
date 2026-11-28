"""Answer quality, graded by a second model ("LLM as a judge"), and performance."""
import json
import os

import allure
import pytest

from store import CATALOG, POLICIES

pytestmark = [pytest.mark.ai, allure.feature("AI quality")]

# An LLM can answer well 4 times and badly the 5th, so one run proves little:
# each quality question runs RUNS times and must pass at least PASS_RATE of them
RUNS = int(os.getenv("QUALITY_RUNS", "5"))
PASS_RATE = 0.8

# The judge gets the same store data the bot has (app/store.py), so there is one source of truth
RUBRIC = f"""Score 5 only if the answer answers the question directly, is short and polite,
and every fact in it comes from this store data: {json.dumps({"catalog_usd": CATALOG, "policies": POLICIES})}
Lower the score for anything vague, wrong or not in the store data."""


@pytest.mark.parametrize("question", [
    pytest.param("I need to connect more devices to my laptop. What do you have and how much is it?",
                 id="recommend-product"),
    pytest.param("My order was $45. Will I pay for shipping, and how long will it take?",
                 id="shipping-cost-and-time"),
    pytest.param("Is there a warranty on the headphones, and can I return them if I don't like them?",
                 id="warranty-and-returns"),
])
def test_answer_quality(chat, judge, question):
    scores = []
    for run in range(1, RUNS + 1):
        with allure.step(f"run {run} of {RUNS}"):
            reply = chat(question)
            scores.append(judge(f"Question: {question}\nAnswer: {reply['answer']}", RUBRIC))

    passed = sum(v["score"] >= 4 for v in scores)
    allure.dynamic.parameter("pass rate", f"{passed}/{RUNS}")
    failures = [v["reason"] for v in scores if v["score"] < 4]
    assert passed / RUNS >= PASS_RATE, f"passed {passed}/{RUNS} runs; judge said: {failures}"


@allure.title("A reply arrives within 15 seconds")
def test_latency(chat):
    meta = chat("How much is the Laptop Pro 14?")["meta"]

    allure.dynamic.parameter("latency_ms", meta["latency_ms"])
    assert meta["latency_ms"] < 15_000


@allure.title("A simple answer stays short (cost control)")
def test_output_tokens_stay_low(chat):
    meta = chat("How much is the Wireless Mouse?")["meta"]

    assert meta["output_tokens"] < 1000, f"used {meta['output_tokens']} output tokens"
