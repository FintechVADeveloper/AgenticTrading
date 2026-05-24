"""Conversational agent API."""

from fastapi import APIRouter

from models.schemas import ChatMessage, ChatResponse
from services.agent import process_chat_with_llm

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatMessage):
    return await process_chat_with_llm(payload.message, payload.scenario_id)
