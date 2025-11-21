"""
Pydantic модели для врачей и записей.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class Doctor(BaseModel):
    """Врач."""
    id: int
    name: str
    specialty: str
    room: Optional[str] = None


class Slot(BaseModel):
    """Временной слот приема."""
    slot_id: str
    doctor_id: int
    datetime: datetime
    is_free: bool


class Appointment(BaseModel):
    """Запись на прием."""
    appointment_id: str
    slot_id: str
    patient_name: str
    symptoms_summary: str
    created_at: datetime