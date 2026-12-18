"""
Modelos SQLAlchemy completos para el sistema dental
"""
from sqlalchemy import Column, Integer, String, Date, DateTime, Text, Boolean
from sqlalchemy import ForeignKey, DECIMAL, Enum, JSON, LargeBinary, Index, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, validates
import enum
from datetime import datetime
import re

Base = declarative_base()

# ==================== ENUMS ====================
class Gender(enum.Enum):
    MALE = 'M'
    FEMALE = 'F'
    OTHER = 'O'
    UNSPECIFIED = 'U'

class ConsultationType(enum.Enum):
    INITIAL = 'initial'
    FOLLOWUP = 'followup'
    EMERGENCY = 'emergency'
    ROUTINE = 'routine'
    SURGERY = 'surgery'

class TreatmentStatus(enum.Enum):
    PLANNED = 'planned'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'

class PaymentStatus(enum.Enum):
    PENDING = 'pending'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    REFUNDED = 'refunded'

# ==================== MODELOS ====================

class Patient(Base):
    __tablename__ = 'patients'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    record_number = Column(String(50), unique=True, nullable=False, index=True)
    curp = Column(String(18), unique=True, index=True)
    rfc = Column(String(13), unique=True, index=True)
    
    # Información personal
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    middle_name = Column(String(100))
    
    gender = Column(Enum(Gender), default=Gender.UNSPECIFIED)
    birth_date = Column(Date, nullable=False)
    
    # Contacto
    email = Column(String(150))
    phone = Column(String(20), nullable=False, index=True)
    mobile_phone = Column(String(20))
    
    # Dirección
    street = Column(String(200))
    exterior_number = Column(String(20))
    interior_number = Column(String(20))
    neighborhood = Column(String(100))
    city = Column(String(100))
    state = Column(String(100))
    postal_code = Column(String(10))
    country = Column(String(50), default='México')
    
    # Contacto de emergencia
    emergency_contact_name = Column(String(150))
    emergency_contact_phone = Column(String(20))
    emergency_contact_relationship = Column(String(50))
    
    # Información adicional
    occupation = Column(String(100))
    marital_status = Column(String(50))
    referred_by = Column(String(100))
    
    # Metadatos
    created_at = Column(DateTime, default=datetime.now, nullable=False)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_active = Column(Boolean, default=True)
    
    # Relaciones
    medical_history = relationship("MedicalHistory", back_populates="patient", uselist=False, cascade="all, delete-orphan")
    consultations = relationship("Consultation", back_populates="patient", cascade="all, delete-orphan")
    treatments = relationship("Treatment", back_populates="patient", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="patient", cascade="all, delete-orphan")
    odontograms = relationship("Odontogram", back_populates="patient", cascade="all, delete-orphan")
    
    # Índices
    __table_args__ = (
        Index('idx_patient_fullname', 'first_name', 'last_name'),
        Index('idx_patient_birthdate', 'birth_date'),
    )
    
    @property
    def full_name(self):
        """Nombre completo del paciente"""
        names = [self.first_name, self.middle_name, self.last_name]
        return ' '.join(filter(None, names))
    
    @property
    def age(self):
        """Edad calculada a partir de la fecha de nacimiento"""
        from datetime import date
        today = date.today()
        return today.year - self.birth_date.year - (
            (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        )
    
    @validates('email')
    def validate_email(self, key, email):
        """Validar formato de email"""
        if email and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            raise ValueError('Formato de email inválido')
        return email
    
    @validates('curp')
    def validate_curp(self, key, curp):
        """Validar formato de CURP"""
        if curp and not re.match(r'^[A-Z]{4}[0-9]{6}[HM][A-Z]{5}[0-9A-Z]{2}$', curp):
            raise ValueError('Formato de CURP inválido')
        return curp
    
    def __repr__(self):
        return f"<Patient(id={self.id}, record='{self.record_number}', name='{self.full_name}')>"


class MedicalHistory(Base):
    __tablename__ = 'medical_histories'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'), unique=True, nullable=False)
    
    # Antecedentes médicos
    allergies = Column(Text)
    chronic_diseases = Column(Text)
    current_medications = Column(Text)
    surgeries = Column(Text)
    hospitalizations = Column(Text)
    family_history = Column(Text)
    observations = Column(Text)
    
    # Hábitos
    smoking = Column(String(50))
    alcohol = Column(String(50))
    drugs = Column(Text)
    diet = Column(String(50))
    exercise = Column(String(50))
    
    # Específico dental
    last_dental_visit = Column(Date)
    oral_hygiene = Column(String(50))
    bruxism = Column(Boolean, default=False)
    
    # Relación
    patient = relationship("Patient", back_populates="medical_history")
    
    __table_args__ = (
        Index('idx_medical_patient', 'patient_id'),
    )
    
    def __repr__(self):
        return f"<MedicalHistory(patient_id={self.patient_id})>"


class Consultation(Base):
    __tablename__ = 'consultations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Información de la consulta
    consultation_date = Column(DateTime, default=datetime.now, nullable=False, index=True)
    consultation_type = Column(Enum(ConsultationType), default=ConsultationType.ROUTINE)
    reason = Column(Text, nullable=False)
    
    # Signos vitales
    blood_pressure = Column(String(20))  # 120/80
    pulse = Column(Integer)
    temperature = Column(DECIMAL(4, 1))
    
    # Examen clínico
    extraoral_exam = Column(Text)
    intraoral_exam = Column(Text)
    oral_mucosa = Column(Text)
    gingiva = Column(Text)
    tongue = Column(Text)
    palate = Column(Text)
    floor_of_mouth = Column(Text)
    
    # Diagnóstico y tratamiento
    diagnosis = Column(Text)
    treatment_plan = Column(Text)
    prognosis = Column(Text)
    recommendations = Column(Text)
    
    # Notas SOAP
    subjective = Column(Text)  # Lo que dice el paciente
    objective = Column(Text)   # Lo que observa el odontólogo
    assessment = Column(Text)  # Evaluación
    plan = Column(Text)        # Plan de tratamiento
    
    # Control
    next_appointment = Column(DateTime)
    status = Column(String(20), default='completed')  # scheduled, completed, cancelled
    
    # Firmas (Base64)
    patient_signature = Column(LargeBinary)
    dentist_signature = Column(LargeBinary)
    signature_date = Column(DateTime)
    
    # Auditoría
    created_by = Column(String(100))
    updated_by = Column(String(100))
    
    # Relaciones
    patient = relationship("Patient", back_populates="consultations")
    treatments = relationship("Treatment", back_populates="consultation", cascade="all, delete-orphan")
    odontograms = relationship("Odontogram", back_populates="consultation", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_consultation_date', 'consultation_date'),
        Index('idx_consultation_patient_date', 'patient_id', 'consultation_date'),
    )
    
    def __repr__(self):
        return f"<Consultation(id={self.id}, patient_id={self.patient_id}, date={self.consultation_date})>"


class Treatment(Base):
    __tablename__ = 'treatments'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'), nullable=False, index=True)
    consultation_id = Column(Integer, ForeignKey('consultations.id', ondelete='CASCADE'), index=True)
    
    # Información del tratamiento
    treatment_code = Column(String(50), index=True)
    description = Column(Text, nullable=False)
    tooth_numbers = Column(String(100))  # Ej: 11,12,13 o 11-15
    surfaces = Column(String(50))        # O, D, M, V, L
    
    # Materiales y procedimiento
    materials_used = Column(Text)
    procedure_details = Column(Text)
    
    # Estado y fechas
    status = Column(Enum(TreatmentStatus), default=TreatmentStatus.PLANNED)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    duration_minutes = Column(Integer)
    
    # Costos
    cost = Column(DECIMAL(10, 2))
    insurance_coverage = Column(DECIMAL(10, 2))
    patient_portion = Column(DECIMAL(10, 2))
    
    # Profesional
    dentist_id = Column(Integer, ForeignKey('dentists.id'))
    assistant_id = Column(Integer, ForeignKey('assistants.id'))
    
    # Relaciones
    patient = relationship("Patient", back_populates="treatments")
    consultation = relationship("Consultation", back_populates="treatments")
    dentist = relationship("Dentist")
    assistant = relationship("Assistant")
    
    __table_args__ = (
        Index('idx_treatment_status', 'status'),
        Index('idx_treatment_date', 'start_date'),
    )
    
    def __repr__(self):
        return f"<Treatment(id={self.id}, description='{self.description[:30]}...', status={self.status})>"


class Odontogram(Base):
    __tablename__ = 'odontograms'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'), nullable=False, index=True)
    consultation_id = Column(Integer, ForeignKey('consultations.id', ondelete='CASCADE'), index=True)
    
    # Datos del odontograma en formato JSON
    tooth_data = Column(JSON)  # {tooth_number: {status: '', surfaces: [], notes: ''}}
    observations = Column(Text)
    
    # Metadatos
    created_at = Column(DateTime, default=datetime.now)
    version = Column(Integer, default=1)
    
    # Relaciones
    patient = relationship("Patient", back_populates="odontograms")
    consultation = relationship("Consultation", back_populates="odontograms")
    
    __table_args__ = (
        Index('idx_odontogram_patient', 'patient_id'),
    )
    
    def __repr__(self):
        return f"<Odontogram(id={self.id}, patient_id={self.patient_id})>"


class Dentist(Base):
    __tablename__ = 'dentists'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    license_number = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    specialty = Column(String(100))
    email = Column(String(150), unique=True)
    phone = Column(String(20))
    signature_image = Column(LargeBinary)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<Dentist(id={self.id}, name='{self.first_name} {self.last_name}')>"


class Assistant(Base):
    __tablename__ = 'assistants'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_number = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(150))
    phone = Column(String(20))
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    def __repr__(self):
        return f"<Assistant(id={self.id}, name='{self.first_name} {self.last_name}')>"


class Payment(Base):
    __tablename__ = 'payments'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'), nullable=False, index=True)
    treatment_id = Column(Integer, ForeignKey('treatments.id'), index=True)
    
    # Información del pago
    amount = Column(DECIMAL(10, 2), nullable=False)
    payment_date = Column(DateTime, default=datetime.now, nullable=False)
    payment_method = Column(String(50))  # cash, credit_card, debit_card, transfer
    invoice_number = Column(String(50), unique=True, index=True)
    
    # Estado
    status = Column(Enum(PaymentStatus), default=PaymentStatus.COMPLETED)
    
    # Relaciones
    patient = relationship("Patient", back_populates="payments")
    treatment = relationship("Treatment")
    
    __table_args__ = (
        Index('idx_payment_date', 'payment_date'),
        Index('idx_payment_invoice', 'invoice_number'),
    )
    
    def __repr__(self):
        return f"<Payment(id={self.id}, amount={self.amount}, status={self.status})>"


# Configuración inicial de la base de datos
def init_database(engine):
    """Inicializar la base de datos creando todas las tablas"""
    Base.metadata.create_all(engine)
    print("✅ Base de datos inicializada correctamente")