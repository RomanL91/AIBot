"""
Pydantic модели для чата.
"""
from typing import List, Literal, Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    """Сообщение в чате."""
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    """Запрос на отправку сообщения."""
    conversation: List[ChatMessage]
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Ответ от ассистента."""
    assistant_reply: str
    session_id: str
    suggestions: Optional[List[dict]] = None  # Для предложений записи к врачу


class BookingRequest(BaseModel):
    """Запрос на запись к врачу."""
    slot_id: str
    patient_name: str
    symptoms_summary: str
    session_id: str