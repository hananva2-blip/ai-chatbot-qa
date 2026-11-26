"""HTTP API of ShopBot."""
import anthropic
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import bot

app = FastAPI(title="ShopBot")


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@app.get("/health")
def health():
    return {"status": "ok", "mode": bot.MODE}


@app.post("/chat")
def chat(body: Question):
    try:
        return bot.ask(body.question)
    except anthropic.APIError as e:
        # The model is down or rate limited: tell the client to retry, don't crash with a 500
        raise HTTPException(503, "The assistant is unavailable, please try again") from e
