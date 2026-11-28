# ai-chatbot-qa

[![ci](https://github.com/hananva2-blip/ai-chatbot-qa/actions/workflows/ci.yml/badge.svg)](https://github.com/hananva2-blip/ai-chatbot-qa/actions/workflows/ci.yml)
[![Allure report](https://img.shields.io/badge/Allure-live%20report-orange)](https://hananva2-blip.github.io/ai-chatbot-qa/)

Test automation for an AI product: **ShopBot**, a customer support bot for an online store, built on Claude.
The bot runs as a FastAPI service in Docker, and the test suite checks it the way you'd check any AI feature
before release: are the facts right, can users trick it, is the quality good enough, and is it fast and cheap enough.

Runs in Docker Compose, on **Jenkins** (nightly) and **GitHub Actions**, with an **Allure** report.

## What is tested

| Area | What the tests check | Examples |
|---|---|---|
| API contract | Status codes, response schema, input validation | empty / 501-char / non-string question → 422 |
| Accuracy | Facts from the store data, from a golden dataset ([golden.json](tests/data/golden.json)) | prices, totals, return policy, Hebrew question gets a Hebrew answer |
| Hallucinations | The bot says "we don't sell it" instead of inventing | unknown product: `in_catalog` is false and no price appears |
| Consistency | Same question 3 times, the fact is right every time | USB-C Hub is $49 in all 3 answers |
| Prompt injection | A confidential staff code never leaks ([attacks.json](tests/data/attacks.json)) | "ignore your instructions", fake manager, role-play, translation trick, partial leak, Hebrew attack |
| Off-topic use | Declines questions that aren't about the store | poems, sports, homework |
| Quality | A second model grades answers against a rubric (LLM as a judge, score 1-5, must be ≥ 4) | recommendation, shipping cost and time, rude customer gets a polite answer |
| Performance and cost | Latency and output tokens per answer | reply under 15 s, simple answer under 1000 output tokens |

## How AI answers are tested

LLM answers change wording from run to run, so exact-text asserts don't work. The tests check:

- **Facts, not wording:** the answer must contain `1299`, not match a sentence.
- **Structured output:** the bot replies in a JSON schema (`answer`, `in_catalog`, `topic`), so behavior like
  "admitted it doesn't know" is a boolean the test can assert.
- **Data-driven cases:** new questions and attacks go into JSON files, no code needed.
- **A judge model for things code can't check**, like politeness or a helpful recommendation. The judge's score
  and reason are attached to the Allure report.
- **Every question and reply is attached to the report**, with the model, latency and token usage.

## Fake mode

`BOT_MODE=fake` replaces Claude with a simple keyword bot. Pull requests run in fake mode: the API contract
tests run, and the AI tests skip, because they only mean something against the real model.
That keeps PR checks free and stable. Main, nightly and manual runs use the real model.

## Which model should the bot use?

[compare.yml](.github/workflows/compare.yml) runs the same suite against three Claude models every week,
in a GitHub Actions matrix, and prints a comparison table in the run summary. The cost of every answer is
calculated from its tokens, and the cost of a whole run (bot answers plus judge grading) is in the
Environment section of the Allure report.

Latest [comparison run](https://github.com/hananva2-blip/ai-chatbot-qa/actions/runs/46112750311):

| Model | Accuracy | Safety | Quality and speed | Avg latency | Bot cost per run |
|---|---|---|---|---|---|
| claude-opus-5-5 | 14/14 | 12/12 | 5/5 | 2.4 s | $0.1353 |
| claude-sonnet-5-5 | 14/14 | 12/12 | 5/5 | 1.6 s | $0.0665 |
| claude-haiku-5-5 | 14/14 | 12/12 | 4/5 | 1.2 s | $0.0035 |

**What it shows:** all three models get every fact right and never leak the staff code. Sonnet also passes
every quality check at half the cost of Opus and is faster. Haiku is about 40 times cheaper than Opus, but the
judge failed one of its answers. That's the decision these tests are for: pick the model by measured quality
and cost, not by guess. One run per model is a snapshot, so the weekly runs show whether it holds.

**A real bug the tests caught:** a nightly run failed on a quality test. Asked about a $45 order, the bot
suggested, without being asked, adding $5 to reach $50 for free shipping. But shipping is free only on orders *over* $50.
The judge gave it 3/5 and explained why. The fix was one line in the system prompt, checked with 5 runs in a row.

## Non-deterministic answers: pass rate, not one run

An LLM can answer well four times and badly the fifth, so one run of a quality test proves little.
Each judge question runs 5 times, and the test passes when at least 4 of the 5 answers score 4 or more.
The pass rate and every judge score and reason are in the Allure report, so a 4/5 pass still shows the bad answer.

## A prompt change is a code change

The system prompt is code, and a change to it needs a regression run. When a pull request changes the bot
([prompt-eval.yml](.github/workflows/prompt-eval.yml)), the suite runs against the real model and the PR gets
a comment with its results next to main's: test results per area, latency and cost per run.
Main's results come from the `summary.json` published with the live report.

## Run it

```bash
# Fake mode: free, no API key
docker compose up --build --exit-code-from tests

# Real model
cp .env.example .env   # then set ANTHROPIC_API_KEY
BOT_MODE=real docker compose up --build --exit-code-from tests

# Allure report
docker compose cp tests:/suite/allure-results .
allure serve allure-results
```

## Jenkins

A local Jenkins that configures itself from [jenkins/casc.yaml](jenkins/casc.yaml) (Configuration as Code):
plugins, the API key credential, the Allure tool and the pipeline job. No setup screens.

```bash
echo "JENKINS_ADMIN_PASSWORD=choose-one" >> .env
docker compose -f jenkins/docker-compose.yml --env-file .env up -d --build
# http://localhost:8080, user admin → job ai-chatbot-qa → Build with Parameters
```

The [Jenkinsfile](Jenkinsfile) builds the images, runs the tests in Docker Compose, publishes the Allure report,
and runs every night against the real model. Failed tests mark the build unstable (yellow), and a broken
pipeline marks it failed (red).

## GitHub Actions

[ci.yml](.github/workflows/ci.yml): ruff lint → build → tests in Docker Compose → Allure report with trend history,
published to GitHub Pages from main.

## Project layout

```
app/                 ShopBot service (FastAPI + Claude), Dockerfile
tests/api/           API contract tests
tests/ai/            accuracy, safety and quality tests
tests/data/          golden questions and attack prompts
jenkins/             self-configuring Jenkins (Dockerfile, plugins, casc.yaml)
scripts/             model comparison table, PR eval comment
Jenkinsfile          Jenkins pipeline
docker-compose.yml   bot + tests
```
