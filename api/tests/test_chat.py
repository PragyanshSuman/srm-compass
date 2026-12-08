"""Ask-AI chat against a fake OpenAI-compatible endpoint."""

import asyncio

import pytest

import app.chat as chat
from app.config import settings


def _cfg(**over):
    base = {"chat_api_key": "k", "chat_api_base": "https://api.groq.com/openai/v1", "chat_model": "llama-3.3-70b-versatile"}
    return settings.__class__(**{**settings.__dict__, **base, **over})


def fake_client(status, body, captured):
    class FakeResp:
        status_code = status

        def json(self):
            return body

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            captured.update(url=url, auth=headers["Authorization"], model=json["model"], messages=json["messages"])
            return FakeResp()

    return FakeClient


SNAP = {"today": {"date": "2026-12-08"}, "attendanceSummary": {"percent": 80}, "attendance": [], "planner": []}


def test_chat_success(monkeypatch):
    captured: dict = {}
    monkeypatch.setattr(chat, "settings", _cfg())
    monkeypatch.setattr(chat.httpx, "AsyncClient", fake_client(200, {"choices": [{"message": {"content": "You can skip 2."}}]}, captured))
    reply = asyncio.run(chat.answer(SNAP, "can i skip?", [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hey"}]))
    assert reply == "You can skip 2."
    assert captured["url"].endswith("/chat/completions")
    assert captured["model"] == "llama-3.3-70b-versatile"
    assert captured["auth"] == "Bearer k"
    assert captured["messages"][0]["role"] == "system" and "Student data" in captured["messages"][0]["content"]
    assert captured["messages"][-1]["content"] == "can i skip?"


def test_chat_no_key(monkeypatch):
    monkeypatch.setattr(chat, "settings", _cfg(chat_api_key=None))
    with pytest.raises(chat.ChatUnavailable):
        asyncio.run(chat.answer(SNAP, "hi", []))


def test_chat_bad_key(monkeypatch):
    monkeypatch.setattr(chat, "settings", _cfg())
    monkeypatch.setattr(chat.httpx, "AsyncClient", fake_client(401, {"error": {"message": "invalid"}}, {}))
    with pytest.raises(chat.ChatUnavailable, match="rejected"):
        asyncio.run(chat.answer(SNAP, "hi", []))
