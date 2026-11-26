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
Jenkinsfile          Jenkins pipeline
docker-compose.yml   bot + tests
```
