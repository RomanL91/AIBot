"""
Клиент для работы с Ollama API.
"""
from typing import Dict, List

import httpx

from app.config import settings


class OllamaClient:
    """Клиент для Ollama API."""
    
    def __init__(self):
        """Инициализация."""
        self.api_url = settings.LLM_API_URL
        self.model_name = settings.LLM_MODEL_NAME
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
    
    async def chat_with_llm(self, messages: List[Dict[str, str]]) -> str:
        """
        Отправляет сообщения в Ollama и получает ответ.
        
        Формат Ollama API:
        POST /api/generate
        {
          "model": "mistral:latest",
          "prompt": "...",
          "stream": false
        }
        
        Args:
            messages: Список сообщений [{"role": "...", "content": "..."}]
            
        Returns:
            Текст ответа модели
        """
        # Формируем единый промпт из сообщений
        prompt = self._format_messages_to_prompt(messages)
        
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(self.api_url, json=payload)
                response.raise_for_status()
                
                result = response.json()
                return result.get("response", "").strip()
                
        except Exception as e:
            print(f"Ошибка при обращении к LLM: {e}")
            return "Извините, произошла ошибка при обработке запроса."
    
    def _format_messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """
        Форматирует список сообщений в единый промпт.
        
        Формат для Mistral:
        <s>[INST] {system_prompt}
        {user_message} [/INST] {assistant_response}</s>[INST] {user_message} [/INST]
        """
        prompt = ""
        
        system_msg = ""
        conversation_msgs = []
        
        # Отделяем system от остальных
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                conversation_msgs.append(msg)
        
        # Формируем промпт
        for i, msg in enumerate(conversation_msgs):
            if msg["role"] == "user":
                if i == 0 and system_msg:
                    # Первое сообщение — добавляем system
                    prompt += f"<s>[INST] {system_msg}\n\n{msg['content']} [/INST]"
                else:
                    prompt += f"[INST] {msg['content']} [/INST]"
            elif msg["role"] == "assistant":
                prompt += f" {msg['content']}</s>"
        
        # Если последнее сообщение от пользователя — промпт уже готов
        # Если нет — добавляем открывающий тег для генерации
        if conversation_msgs and conversation_msgs[-1]["role"] == "user":
            if not prompt.endswith("[/INST]"):
                prompt += "[/INST]"
        
        return prompt


# Глобальный экземпляр
llm_client = OllamaClient()