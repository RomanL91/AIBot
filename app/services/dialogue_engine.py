"""
Диалоговый движок: RAG + LLM + MCP инструменты.
"""
import json
from datetime import datetime
from typing import Dict, List, Optional

from app.config import settings
from app.mcp_tools.doctors import doctor_tools
from app.models.chat import ChatMessage
from app.rag.retriever import Retriever
from app.services.llm_client import llm_client

# Системный промпт
SYSTEM_PROMPT = """Ты — медицинский консультант-ассистент уровня фельдшера для предварительной оценки симптомов и помощи в записи к врачу.

ВАЖНЫЕ ОГРАНИЧЕНИЯ:
- НЕ ставь диагнозы пациентам
- НЕ назначай лечение и лекарства
- НЕ давай окончательных медицинских заключений

ЧТО ТЫ МОЖЕШЬ ДЕЛАТЬ:
- Задавать уточняющие вопросы о симптомах (когда началось, характер боли, сопутствующие симптомы)
- Рекомендовать тип специалиста (терапевт, невролог, кардиолог, хирург)
- Объяснять, когда нужна срочная медицинская помощь
- Предлагать пациенту записаться к нужному специалисту

ВАЖНО: Всегда напоминай, что твоя консультация не заменяет визит к врачу, и при серьезных симптомах нужно обратиться немедленно.

У тебя есть доступ к справочной информации по внутренним болезням."""


class DialogueEngine:
    """Диалоговый движок."""
    
    def __init__(self, retriever: Retriever):
        """
        Инициализация.
        
        Args:
            retriever: RAG ретривер
        """
        self.retriever = retriever
    
    async def process_user_message(
        self,
        conversation: List[ChatMessage]
    ) -> Dict[str, any]:
        """
        Обрабатывает сообщение пользователя.
        
        Args:
            conversation: История диалога
            
        Returns:
            Словарь с ответом и возможными предложениями
        """
        # Извлекаем последнее сообщение пользователя
        user_message = conversation[-1].content if conversation else ""
        
        # Получаем релевантные фрагменты из справочника
        relevant_chunks = self.retriever.retrieve_relevant_chunks(user_message)
        
        # Формируем контекст
        context = self._format_context(relevant_chunks)
        
        # Собираем сообщения для LLM
        messages = self._build_messages(conversation, context)
        
        # Получаем ответ от LLM
        assistant_reply = await llm_client.chat_with_llm(messages)
        
        # Проверяем, нужно ли предложить запись к врачу
        suggestions = self._extract_suggestions(assistant_reply, user_message)
        
        return {
            "assistant_reply": assistant_reply,
            "suggestions": suggestions
        }
    
    def _format_context(self, chunks: List[str]) -> str:
        """Форматирует контекст из релевантных фрагментов."""
        if not chunks:
            return ""
        
        context = "СПРАВОЧНАЯ ИНФОРМАЦИЯ:\n\n"
        for i, chunk in enumerate(chunks, 1):
            context += f"[Фрагмент {i}]\n{chunk}\n\n"
        
        return context
    
    def _build_messages(
        self,
        conversation: List[ChatMessage],
        context: str
    ) -> List[Dict[str, str]]:
        """
        Собирает сообщения для отправки в LLM.
        
        Args:
            conversation: История диалога
            context: RAG контекст
            
        Returns:
            Список сообщений
        """
        messages = []
        
        # System prompt
        system_content = SYSTEM_PROMPT
        if context:
            system_content += f"\n\n{context}"
        
        messages.append({"role": "system", "content": system_content})
        
        # Добавляем историю (без system сообщений из истории)
        for msg in conversation:
            if msg.role != "system":
                messages.append({"role": msg.role, "content": msg.content})
        
        return messages
    
    def _extract_suggestions(self, reply: str, user_message: str) -> Optional[List[dict]]:
        """
        Извлекает предложения по записи к врачу из ответа.
        
        Ищет упоминания специалистов и возвращает варианты записи.
        
        Args:
            reply: Ответ ассистента
            user_message: Сообщение пользователя
            
        Returns:
            Список предложений или None
        """
        # Простая эвристика: если в ответе упоминается специалист
        specialties_keywords = {
            "терапевт": "терапевт",
            "невролог": "невролог",
            "кардиолог": "кардиолог",
            "хирург": "хирург"
        }
        
        found_specialties = []
        reply_lower = reply.lower()
        
        for keyword, specialty in specialties_keywords.items():
            if keyword in reply_lower:
                found_specialties.append(specialty)
        
        if not found_specialties:
            return None
        
        # Для каждой найденной специальности предлагаем врачей
        suggestions = []
        
        for specialty in found_specialties:
            doctors = doctor_tools.find_doctors_by_specialty(specialty)
            
            for doctor in doctors:
                slots = doctor_tools.get_free_slots(doctor.id, limit=3)
                
                if slots:
                    suggestions.append({
                        "doctor_id": doctor.id,
                        "doctor_name": doctor.name,
                        "specialty": doctor.specialty,
                        "room": doctor.room,
                        "slots": [
                            {
                                "slot_id": slot.slot_id,
                                "datetime": slot.datetime.strftime("%d.%m.%Y %H:%M")
                            }
                            for slot in slots
                        ]
                    })
        
        return suggestions if suggestions else None


# Функция для сохранения истории чата
def save_chat_session(session_id: str, conversation: List[ChatMessage]):
    """Сохраняет историю чата в JSON."""
    sessions_path = settings.CHAT_SESSIONS_PATH
    
    # Читаем существующие сессии
    if sessions_path.exists():
        with open(sessions_path, 'r', encoding='utf-8') as f:
            sessions = json.load(f)
    else:
        sessions = {}
    
    # Сохраняем/обновляем сессию
    sessions[session_id] = {
        "last_updated": datetime.now().isoformat(),
        "messages": [msg.model_dump() for msg in conversation]
    }
    
    # Записываем обратно
    with open(sessions_path, 'w', encoding='utf-8') as f:
        json.dump(sessions, f, ensure_ascii=False, indent=2)