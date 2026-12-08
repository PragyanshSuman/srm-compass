from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import chat
from ..deps import current_session
from ..store import Session
from ..student import get_snapshot

router = APIRouter(prefix="/api/student", tags=["student"])


@router.get("/snapshot")
async def snapshot(refresh: bool = False, session: Session = Depends(current_session)):
    """Everything at once: what the dashboard loads."""
    return await get_snapshot(session, refresh)


@router.get("/profile")
async def profile(session: Session = Depends(current_session)):
    s = await get_snapshot(session)
    return {"netId": s["netId"], "profile": s["profile"], "fetchedAt": s["fetchedAt"]}


@router.get("/attendance")
async def attendance(session: Session = Depends(current_session)):
    s = await get_snapshot(session)
    return {"attendance": s["attendance"], "summary": s["attendanceSummary"], "fetchedAt": s["fetchedAt"]}


@router.get("/marks")
async def marks(session: Session = Depends(current_session)):
    s = await get_snapshot(session)
    return {"marks": s["marks"], "fetchedAt": s["fetchedAt"]}


@router.get("/timetable")
async def timetable(session: Session = Depends(current_session)):
    s = await get_snapshot(session)
    return {"timetable": s["timetable"], "today": s["today"], "courses": s["courses"]}


@router.get("/planner")
async def planner(session: Session = Depends(current_session)):
    s = await get_snapshot(session)
    return {"planner": s["planner"], "today": s["today"]}


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict] = Field(default_factory=list, max_length=40)


@router.post("/chat")
async def ask(body: ChatBody, session: Session = Depends(current_session)):
    s = await get_snapshot(session)
    try:
        reply = await chat.answer(s, body.message, body.history)
    except chat.ChatUnavailable as e:
        raise HTTPException(503, {"code": "chat_unavailable", "message": str(e)})
    return {"reply": reply}
