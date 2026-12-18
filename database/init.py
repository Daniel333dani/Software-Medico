"""
Paquete de base de datos del sistema dental
"""
from database.models import Base, Patient, MedicalHistory, Consultation
from database.connection_manager import ConnectionManager
from database.crud import PatientRepository, ConsultationRepository

__all__ = [
    'Base',
    'Patient', 
    'MedicalHistory',
    'Consultation',
    'ConnectionManager',
    'PatientRepository',
    'ConsultationRepository'
]