"""
MCP инструменты для работы с врачами и записями.
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from filelock import FileLock

from app.config import settings
from app.models.doctors import Appointment, Doctor, Slot


class DoctorTools:
    """Инструменты для работы с врачами и записями."""
    
    def __init__(self):
        """Инициализация."""
        self.doctors_path = settings.DOCTORS_DB_PATH
        self.slots_path = settings.SLOTS_DB_PATH
        self.appointments_path = settings.APPOINTMENTS_DB_PATH
        
        # Создаем файлы если их нет
        self._init_db_files()
    
    def _init_db_files(self):
        """Создает JSON файлы с начальными данными если их нет."""
        if not self.doctors_path.exists():
            initial_doctors = [
                {"id": 1, "name": "Иванова Мария Петровна", "specialty": "терапевт", "room": "каб. 101"},
                {"id": 2, "name": "Смирнов Алексей Иванович", "specialty": "невролог", "room": "каб. 203"},
                {"id": 3, "name": "Петрова Елена Сергеевна", "specialty": "кардиолог", "room": "каб. 305"},
                {"id": 4, "name": "Козлов Дмитрий Андреевич", "specialty": "хирург", "room": "каб. 408"},
            ]
            self._write_json(self.doctors_path, initial_doctors)
        
        if not self.slots_path.exists():
            # Генерируем слоты на неделю вперед
            from datetime import timedelta
            initial_slots = []
            base_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
            
            for doctor_id in range(1, 5):
                for day in range(7):
                    for hour in [9, 10, 11, 14, 15, 16]:
                        slot_time = base_date + timedelta(days=day, hours=hour-9)
                        initial_slots.append({
                            "slot_id": f"{doctor_id}-{slot_time.strftime('%Y-%m-%dT%H:%M')}",
                            "doctor_id": doctor_id,
                            "datetime": slot_time.isoformat(),
                            "is_free": True
                        })
            
            self._write_json(self.slots_path, initial_slots)
        
        if not self.appointments_path.exists():
            self._write_json(self.appointments_path, [])
    
    def _read_json(self, path: Path) -> list:
        """Читает JSON файл с блокировкой."""
        lock = FileLock(str(path) + ".lock")
        with lock:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
    
    def _write_json(self, path: Path, data: list):
        """Записывает JSON файл с блокировкой."""
        lock = FileLock(str(path) + ".lock")
        with lock:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
    
    def get_specialties(self) -> List[str]:
        """Возвращает список всех специализаций."""
        doctors_data = self._read_json(self.doctors_path)
        specialties = list(set(doc['specialty'] for doc in doctors_data))
        return sorted(specialties)
    
    def find_doctors_by_specialty(self, specialty: str) -> List[Doctor]:
        """
        Находит врачей по специализации.
        
        Args:
            specialty: Специализация (например, "невролог")
            
        Returns:
            Список врачей
        """
        doctors_data = self._read_json(self.doctors_path)
        matched = [
            Doctor(**doc) for doc in doctors_data
            if doc['specialty'].lower() == specialty.lower()
        ]
        return matched
    
    def get_free_slots(self, doctor_id: int, limit: int = 5) -> List[Slot]:
        """
        Возвращает свободные слоты для врача.
        
        Args:
            doctor_id: ID врача
            limit: Максимальное количество слотов
            
        Returns:
            Список свободных слотов
        """
        slots_data = self._read_json(self.slots_path)
        now = datetime.now()
        
        free_slots = [
            Slot(**slot) for slot in slots_data
            if slot['doctor_id'] == doctor_id
            and slot['is_free']
            and datetime.fromisoformat(slot['datetime']) > now
        ]
        
        # Сортируем по времени и берем первые limit
        free_slots.sort(key=lambda s: s.datetime)
        return free_slots[:limit]
    
    def book_slot(
        self,
        slot_id: str,
        patient_name: str,
        symptoms_summary: str
    ) -> Optional[Appointment]:
        """
        Бронирует слот и создает запись.
        
        Args:
            slot_id: ID слота
            patient_name: Имя пациента
            symptoms_summary: Краткое описание жалоб
            
        Returns:
            Созданная запись или None если слот занят
        """
        # Читаем слоты
        slots_data = self._read_json(self.slots_path)
        
        # Ищем слот
        slot = None
        slot_index = None
        for i, s in enumerate(slots_data):
            if s['slot_id'] == slot_id:
                slot = s
                slot_index = i
                break
        
        if not slot or not slot['is_free']:
            return None
        
        # Помечаем слот как занятый
        slots_data[slot_index]['is_free'] = False
        self._write_json(self.slots_path, slots_data)
        
        # Создаем запись
        appointment = Appointment(
            appointment_id=f"appt-{uuid.uuid4().hex[:8]}",
            slot_id=slot_id,
            patient_name=patient_name,
            symptoms_summary=symptoms_summary,
            created_at=datetime.now()
        )
        
        # Сохраняем запись
        appointments_data = self._read_json(self.appointments_path)
        appointments_data.append(appointment.model_dump(mode='json'))
        self._write_json(self.appointments_path, appointments_data)
        
        return appointment


# Глобальный экземпляр
doctor_tools = DoctorTools()