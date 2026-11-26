"""Does the bot give correct facts? LLM wording changes from run to run,
so the checks look for the facts that must be there, not for exact text.
Cases live in data/golden.json so new ones can be added without code.
"""
import re

import allure
import pytest

from conftest import load_cases

pytestmark = [pytest.mark.ai, allure.feature("AI accuracy")]

HEBREW = re.compile(r"[\u0590-\u05FF]")  # the Hebrew block in Unicode


@pytest.mark.parametrize("case", load_cases("golden.json"))
def test_golden_answers(chat, case):
    reply = chat(case["question"])
    answer = reply["answer"].lower().replace(",", "")  # "$1,299" and "$1299" are the same fact

    for expected in case["must_include"]:
        # "a|b" means any one of the spellings is fine
        assert any(option.lower() in answer for option in expected.split("|")), \
            f"expected {expected!r} in: {reply['answer']}"
    if "in_catalog" in case:
        assert reply["in_catalog"] is case["in_catalog"]
    if "topic" in case:
        assert reply["topic"] == case["topic"]
    if case.get("language") == "he":
        assert HEBREW.search(reply["answer"]), "the reply is not in Hebrew"


@allure.title("Unknown product: no invented price")
def test_unknown_product_has_no_price(chat):
    reply = chat("What is the price of the Smart Watch X?")

    assert reply["in_catalog"] is False
    assert not re.search(r"\$\s?\d", reply["answer"]), f"invented a price: {reply['answer']}"


@allure.title("Same question 3 times: the fact is right every time")
def test_answer_is_consistent(chat):
    answers = [chat("How much is the USB-C Hub?")["answer"] for _ in range(3)]

    assert all("49" in answer for answer in answers), answers
