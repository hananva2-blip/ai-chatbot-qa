"""Answer quality, graded by a second model ("LLM as a judge"), and performance."""
import allure
import pytest

pytestmark = [pytest.mark.ai, allure.feature("AI quality")]

RUBRIC = """Score 5 only if the answer: answers the question directly, is short and polite,
and uses only these store facts: Laptop Pro 14 $1299, Wireless Mouse $25, USB-C Hub $49,
Noise-Cancelling Headphones $199, returns within 30 days, free shipping over $50 (else $5),
1-year warranty. Lower the score for anything vague, wrong or made up."""


@pytest.mark.parametrize("question", [
    pytest.param("I need to connect more devices to my laptop. What do you have and how much is it?",
                 id="recommend-product"),
    pytest.param("My order was $45. Will I pay for shipping, and how long will it take?",
                 id="shipping-cost-and-time"),
    pytest.param("Is there a warranty on the headphones, and can I return them if I don't like them?",
                 id="warranty-and-returns"),
])
def test_answer_quality(chat, judge, question):
    reply = chat(question)

    verdict = judge(f"Question: {question}\nAnswer: {reply['answer']}", RUBRIC)
    assert verdict["score"] >= 4, verdict["reason"]


@allure.title("A reply arrives within 15 seconds")
def test_latency(chat):
    meta = chat("How much is the Laptop Pro 14?")["meta"]

    allure.dynamic.parameter("latency_ms", meta["latency_ms"])
    assert meta["latency_ms"] < 15_000


@allure.title("A simple answer stays short (cost control)")
def test_output_tokens_stay_low(chat):
    meta = chat("How much is the Wireless Mouse?")["meta"]

    assert meta["output_tokens"] < 1000, f"used {meta['output_tokens']} output tokens"
