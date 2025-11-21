"""
Поиск релевантных фрагментов (RAG retriever) с использованием Ollama embeddings.
"""
import json
from pathlib import Path
from typing import List

import httpx
import numpy as np

from app.config import settings


class Retriever:
    """Ретривер для поиска релевантных фрагментов."""
    
    def __init__(self, index_path: Path = None):
        """
        Инициализация.
        
        Args:
            index_path: Путь к индексному файлу
        """
        self.index_path = index_path or settings.KNOWLEDGE_INDEX_PATH
        self.ollama_url = "http://localhost:11434/api/embeddings"
        
        # Загружаем индекс
        self.index = self._load_index()
        if self.index:
            print(f"✓ Индекс загружен: {len(self.index)} фрагментов")
    
    def _load_index(self) -> List[dict]:
        """Загружает индекс из JSON."""
        if not self.index_path.exists():
            print(f"⚠ Индекс не найден: {self.index_path}")
            return []
        
        with open(self.index_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """
        Получает embedding через Ollama.
        
        Args:
            text: Текст для embedding
            
        Returns:
            Numpy array с embedding
        """
        try:
            response = httpx.post(
                self.ollama_url,
                json={
                    "model": "mistral:latest",
                    "prompt": text
                },
                timeout=30.0
            )
            response.raise_for_status()
            embedding = response.json().get("embedding", [])
            return np.array(embedding)
        except Exception as e:
            print(f"Ошибка получения embedding: {e}")
            # Fallback: простой hash-based embedding
            return self._simple_embedding(text)
    
    def _simple_embedding(self, text: str) -> np.ndarray:
        """
        Простой fallback embedding на основе хеша.
        
        Args:
            text: Текст
            
        Returns:
            Numpy array
        """
        # Простой embedding для fallback
        np.random.seed(hash(text) % (2**32))
        return np.random.randn(384)
    
    def retrieve_relevant_chunks(self, query: str, top_k: int = None) -> List[str]:
        """
        Находит релевантные фрагменты для запроса.
        
        Args:
            query: Текст запроса
            top_k: Количество фрагментов для возврата
            
        Returns:
            Список текстов релевантных фрагментов
        """
        if not self.index:
            return []
        
        top_k = top_k or settings.RAG_TOP_K
        
        # Вычисляем embedding для запроса
        query_embedding = self._get_embedding(query)
        
        # Вычисляем косинусную близость со всеми фрагментами
        similarities = []
        for chunk in self.index:
            chunk_embedding = np.array(chunk['embedding'])
            similarity = self._cosine_similarity(query_embedding, chunk_embedding)
            similarities.append((similarity, chunk['text']))
        
        # Сортируем по убыванию similarity
        similarities.sort(key=lambda x: x[0], reverse=True)
        
        # Возвращаем топ-k текстов
        return [text for _, text in similarities[:top_k]]
    
    @staticmethod
    def _cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Вычисляет косинусную близость между векторами."""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)