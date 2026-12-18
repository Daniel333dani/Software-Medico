"""
Operaciones CRUD para el sistema dental
"""
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, and_, func, desc, extract, between
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, date, timedelta
import logging

from database.models import (
    Patient, MedicalHistory, Consultation, 
    Treatment, Odontogram, Payment, Dentist
)

logger = logging.getLogger(__name__)


class PatientRepository:
    """Repositorio para operaciones de pacientes"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, patient_data: Dict[str, Any]) -> Patient:
        """Crear nuevo paciente"""
        try:
            # Verificar duplicados por CURP
            if patient_data.get('curp'):
                existing = self.session.query(Patient).filter(
                    Patient.curp == patient_data['curp']
                ).first()
                if existing:
                    raise ValueError(f"Ya existe un paciente con CURP: {patient_data['curp']}")
            
            # Crear paciente
            patient = Patient(**patient_data)
            self.session.add(patient)
            self.session.flush()  # Para obtener el ID
            
            # Crear historial médico vacío
            medical_history = MedicalHistory(patient_id=patient.id)
            self.session.add(medical_history)
            
            logger.info(f"✅ Paciente creado: {patient.record_number}")
            return patient
            
        except Exception as e:
            logger.error(f"❌ Error al crear paciente: {e}")
            raise
    
    def update(self, patient_id: int, patient_data: Dict[str, Any]) -> Optional[Patient]:
        """Actualizar paciente existente"""
        try:
            patient = self.session.query(Patient).filter(Patient.id == patient_id).first()
            if not patient:
                raise ValueError(f"Paciente con ID {patient_id} no encontrado")
            
            # Actualizar campos
            for key, value in patient_data.items():
                if hasattr(patient, key):
                    setattr(patient, key, value)
            
            patient.updated_at = datetime.now()
            self.session.commit()
            
            logger.info(f"✅ Paciente actualizado: {patient.record_number}")
            return patient
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"❌ Error al actualizar paciente: {e}")
            raise
    
    def get_by_id(self, patient_id: int) -> Optional[Patient]:
        """Obtener paciente por ID"""
        return self.session.query(Patient).filter(
            Patient.id == patient_id,
            Patient.is_active == True
        ).first()
    
    def get_by_record(self, record_number: str) -> Optional[Patient]:
        """Obtener paciente por número de expediente"""
        return self.session.query(Patient).filter(
            Patient.record_number == record_number,
            Patient.is_active == True
        ).first()
    
    def get_by_curp(self, curp: str) -> Optional[Patient]:
        """Obtener paciente por CURP"""
        return self.session.query(Patient).filter(
            Patient.curp == curp,
            Patient.is_active == True
        ).first()
    
    def search(self, search_term: str, limit: int = 50) -> List[Patient]:
        """Buscar pacientes por múltiples criterios"""
        if not search_term or search_term.strip() == "":
            return self.session.query(Patient).filter(
                Patient.is_active == True
            ).order_by(desc(Patient.created_at)).limit(limit).all()
        
        term = f"%{search_term.strip()}%"
        
        query = self.session.query(Patient).filter(
            Patient.is_active == True,
            or_(
                Patient.record_number.ilike(term),
                Patient.curp.ilike(term),
                Patient.first_name.ilike(term),
                Patient.last_name.ilike(term),
                Patient.phone.ilike(term),
                Patient.email.ilike(term)
            )
        )
        
        return query.order_by(desc(Patient.created_at)).limit(limit).all()
    
    def get_with_details(self, patient_id: int) -> Optional[Patient]:
        """Obtener paciente con todos sus detalles relacionados"""
        return self.session.query(Patient).options(
            joinedload(Patient.medical_history),
            joinedload(Patient.consultations),
            joinedload(Patient.treatments),
            joinedload(Patient.odontograms),
            joinedload(Patient.payments)
        ).filter(
            Patient.id == patient_id,
            Patient.is_active == True
        ).first()
    
    def delete(self, patient_id: int, soft_delete: bool = True) -> bool:
        """Eliminar paciente (por defecto eliminación lógica)"""
        try:
            patient = self.get_by_id(patient_id)
            if not patient:
                return False
            
            if soft_delete:
                # Eliminación lógica
                patient.is_active = False
                patient.updated_at = datetime.now()
            else:
                # Eliminación física
                self.session.delete(patient)
            
            self.session.commit()
            logger.info(f"✅ Paciente {'desactivado' if soft_delete else 'eliminado'}: {patient.record_number}")
            return True
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"❌ Error al eliminar paciente: {e}")
            return False
    
    def get_all(self, active_only: bool = True) -> List[Patient]:
        """Obtener todos los pacientes"""
        query = self.session.query(Patient)
        
        if active_only:
            query = query.filter(Patient.is_active == True)
        
        return query.order_by(desc(Patient.created_at)).all()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Obtener estadísticas de pacientes"""
        total = self.session.query(func.count(Patient.id)).filter(
            Patient.is_active == True
        ).scalar() or 0
        
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        
        new_this_week = self.session.query(func.count(Patient.id)).filter(
            Patient.is_active == True,
            func.date(Patient.created_at) >= week_ago
        ).scalar() or 0
        
        # Pacientes por género
        gender_stats = self.session.query(
            Patient.gender,
            func.count(Patient.id).label('count')
        ).filter(
            Patient.is_active == True
        ).group_by(Patient.gender).all()
        
        return {
            'total': total,
            'new_this_week': new_this_week,
            'gender_stats': {str(g): c for g, c in gender_stats}
        }


class ConsultationRepository:
    """Repositorio para operaciones de consultas"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create(self, consultation_data: Dict[str, Any]) -> Consultation:
        """Crear nueva consulta"""
        consultation = Consultation(**consultation_data)
        self.session.add(consultation)
        logger.info(f"✅ Consulta creada para paciente ID: {consultation_data.get('patient_id')}")
        return consultation
    
    def get_by_patient(self, patient_id: int) -> List[Consultation]:
        """Obtener consultas de un paciente"""
        return self.session.query(Consultation).filter(
            Consultation.patient_id == patient_id
        ).order_by(desc(Consultation.consultation_date)).all()
    
    def get_by_date_range(self, start_date: date, end_date: date) -> List[Consultation]:
        """Obtener consultas por rango de fechas"""
        return self.session.query(Consultation).filter(
            between(func.date(Consultation.consultation_date), start_date, end_date)
        ).order_by(Consultation.consultation_date).all()
    
    def get_daily_appointments(self, target_date: date) -> List[Consultation]:
        """Obtener citas del día"""
        return self.session.query(Consultation).join(Patient).filter(
            func.date(Consultation.consultation_date) == target_date,
            Consultation.status == 'scheduled'
        ).order_by(Consultation.consultation_date).all()


class ReportService:
    """Servicio para generación de reportes"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_monthly_statistics(self, year: int, month: int) -> Dict[str, Any]:
        """Obtener estadísticas mensuales"""
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        # Consultas del mes
        consultations = self.session.query(func.count(Consultation.id)).filter(
            between(func.date(Consultation.consultation_date), start_date, end_date)
        ).scalar() or 0
        
        # Nuevos pacientes del mes
        new_patients = self.session.query(func.count(Patient.id)).filter(
            between(func.date(Patient.created_at), start_date, end_date),
            Patient.is_active == True
        ).scalar() or 0
        
        # Ingresos del mes
        revenue = self.session.query(func.sum(Payment.amount)).filter(
            between(func.date(Payment.payment_date), start_date, end_date),
            Payment.status == 'completed'
        ).scalar() or 0
        
        return {
            'consultations': consultations,
            'new_patients': new_patients,
            'revenue': float(revenue),
            'period': f"{month:02d}/{year}"
        }
    
    def get_financial_report(self, start_date: date, end_date: date) -> Dict[str, Any]:
        """Obtener reporte financiero por período"""
        payments = self.session.query(Payment).join(Patient).filter(
            between(func.date(Payment.payment_date), start_date, end_date)
        ).all()
        
        total = sum(p.amount for p in payments)
        
        # Agrupar por método de pago
        by_method = {}
        for payment in payments:
            method = payment.payment_method or 'unknown'
            by_method[method] = by_method.get(method, 0) + float(payment.amount)
        
        return {
            'total': float(total),
            'payment_count': len(payments),
            'by_method': by_method,
            'period': f"{start_date} - {end_date}"
        }