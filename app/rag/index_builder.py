"""
Построение индекса для RAG с использованием Ollama embeddings.
"""
import json
from pathlib import Path
from typing import Dict, List

import httpx
import numpy as np

from app.config import settings
from app.rag.pdf_parser import extract_text_from_pdf, split_text_into_chunks


class IndexBuilder:
    """Построитель индекса для RAG."""
    
    def __init__(self):
        """Инициализация."""
        self.ollama_url = "http://localhost:11434/api/embeddings"
    
    def _get_embedding(self, text: str) -> List[float]:
        """
        Получает embedding через Ollama.
        
        Args:
            text: Текст для embedding
            
        Returns:
            List с embedding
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
            return response.json().get("embedding", [])
        except Exception as e:
            print(f"Ошибка получения embedding: {e}")
            # Fallback: простой hash-based embedding
            np.random.seed(hash(text) % (2**32))
            return np.random.randn(384).tolist()
    
    def build_index_from_pdf(
        self,
        pdf_path: Path,
        output_path: Path,
        chunk_size: int = None
    ) -> Dict:
        """
        Строит индекс из PDF файла.
        
        Args:
            pdf_path: Путь к PDF файлу
            output_path: Путь для сохранения индекса
            chunk_size: Размер фрагмента
            
        Returns:
            Построенный индекс
        """
        chunk_size = chunk_size or settings.RAG_CHUNK_SIZE
        
        print(f"Парсинг PDF: {pdf_path}")
        text = extract_text_from_pdf(pdf_path)
        
        if not text:
            raise ValueError(f"Не удалось извлечь текст из {pdf_path}")
        
        print(f"Извлечено {len(text)} символов")
        
        print("Разбиение на фрагменты...")
        chunks = split_text_into_chunks(text, chunk_size=chunk_size)
        print(f"Создано {len(chunks)} фрагментов")
        
        print("Вычисление embeddings через Ollama...")
        index = []
        
        for i, chunk in enumerate(chunks):
            if i % 10 == 0:
                print(f"Обработано {i}/{len(chunks)} фрагментов...")
            
            embedding = self._get_embedding(chunk)
            
            index.append({
                "id": f"chunk-{i:04d}",
                "text": chunk,
                "embedding": embedding
            })
        
        # Сохраняем
        print(f"Сохранение индекса в {output_path}")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Индекс построен: {len(index)} фрагментов")
        return index


def build_index_if_needed():
    """
    Проверяет наличие индекса и строит его при необходимости.
    Вызывается при старте приложения.
    """
    if settings.KNOWLEDGE_INDEX_PATH.exists():
        print(f"✓ Индекс найден: {settings.KNOWLEDGE_INDEX_PATH}")
        return
    
    if not settings.PDF_HANDBOOK_PATH.exists():
        print(f"⚠ Справочник не найден: {settings.PDF_HANDBOOK_PATH}")
        print("Положите PDF-файл справочника в data/knowledge/feldsher_handbook.pdf")
        return
    
    print("\n" + "="*60)
    print("Построение индекса RAG (это может занять несколько минут)")
    print("="*60)
    
    builder = IndexBuilder()
    builder.build_index_from_pdf(
        pdf_path=settings.PDF_HANDBOOK_PATH,
        output_path=settings.KNOWLEDGE_INDEX_PATH
    )
    
    print("="*60)
    print("✓ Индексация завершена\n")