"""
Validadores para formularios del sistema dental
"""
import re
from datetime import datetime, date
from typing import Optional, Tuple

class Validators:
    """Clase con métodos de validación estáticos"""
    
    @staticmethod
    def validate_curp(curp: str) -> Tuple[bool, str]:
        """
        Validar formato de CURP mexicana
        
        Returns:
            (es_valido, mensaje_error)
        """
        if not curp:
            return True, ""
        
        curp = curp.strip().upper()
        
        # Longitud
        if len(curp) != 18:
            return False, "El CURP debe tener 18 caracteres"
        
        # Patrón básico
        pattern = r'^[A-Z]{4}[0-9]{6}[HM][A-Z]{5}[0-9A-Z]{2}$'
        if not re.match(pattern, curp):
            return False, "Formato de CURP inválido"
        
        # Validar fecha en CURP
        try:
            year = int(curp[4:6])
            month = int(curp[6:8])
            day = int(curp[8:10])
            
            # Ajustar año
            current_year_short = datetime.now().year % 100
            if year <= current_year_short:
                year += 2000
            else:
                year += 1900
            
            # Verificar fecha válida
            date(year, month, day)
            
        except (ValueError, IndexError):
            return False, "Fecha en CURP inválida"
        
        return True, ""
    
    @staticmethod
    def validate_rfc(rfc: str) -> Tuple[bool, str]:
        """
        Validar formato de RFC mexicano
        """
        if not rfc:
            return True, ""
        
        rfc = rfc.strip().upper()
        
        # Longitudes válidas
        if len(rfc) not in [12, 13]:
            return False, "RFC debe tener 12 o 13 caracteres"
        
        # Patrón básico
        pattern = r'^[A-Z&Ñ]{3,4}[0-9]{6}[A-Z0-9]{3}$'
        if not re.match(pattern, rfc):
            return False, "Formato de RFC inválido"
        
        # Para personas físicas (13 caracteres)
        if len(rfc) == 13:
            try:
                year = int(rfc[4:6])
                month = int(rfc[6:8])
                day = int(rfc[8:10])
                
                current_year_short = datetime.now().year % 100
                if year <= current_year_short:
                    year += 2000
                else:
                    year += 1900
                
                date(year, month, day)
                
            except (ValueError, IndexError):
                return False, "Fecha en RFC inválida"
        
        return True, ""
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """
        Validar formato de email
        """
        if not email:
            return True, ""
        
        email = email.strip()
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(pattern, email):
            return False, "Formato de email inválido"
        
        return True, ""
    
    @staticmethod
    def validate_phone(phone: str) -> Tuple[bool, str]:
        """
        Validar número de teléfono
        """
        if not phone:
            return True, ""
        
        # Limpiar caracteres no numéricos
        digits = re.sub(r'[^\d]', '', phone)
        
        # Validar que tenga 10 dígitos (para México)
        if len(digits) != 10:
            return False, "Teléfono debe tener 10 dígitos"
        
        # Validar que todos sean dígitos
        if not digits.isdigit():
            return False, "Teléfono contiene caracteres inválidos"
        
        return True, ""
    
    @staticmethod
    def validate_postal_code(postal_code: str) -> Tuple[bool, str]:
        """
        Validar código postal mexicano
        """
        if not postal_code:
            return True, ""
        
        postal_code = postal_code.strip()
        
        # Debe tener 5 dígitos
        if len(postal_code) != 5:
            return False, "Código postal debe tener 5 dígitos"
        
        if not postal_code.isdigit():
            return False, "Código postal debe contener solo dígitos"
        
        return True, ""
    
    @staticmethod
    def validate_date_not_future(date_obj: date) -> Tuple[bool, str]:
        """
        Validar que una fecha no sea futura
        """
        if date_obj > datetime.now().date():
            return False, "La fecha no puede ser futura"
        return True, ""
    
    @staticmethod
    def validate_required(value: str, field_name: str) -> Tuple[bool, str]:
        """
        Validar campo obligatorio
        """
        if not value or not value.strip():
            return False, f"{field_name} es obligatorio"
        return True, ""
    
    @staticmethod
    def validate_min_length(value: str, min_len: int, field_name: str) -> Tuple[bool, str]:
        """
        Validar longitud mínima
        """
        if value and len(value.strip()) < min_len:
            return False, f"{field_name} debe tener al menos {min_len} caracteres"
        return True, ""
    
    @staticmethod
    def validate_max_length(value: str, max_len: int, field_name: str) -> Tuple[bool, str]:
        """
        Validar longitud máxima
        """
        if value and len(value.strip()) > max_len:
            return False, f"{field_name} no puede exceder {max_len} caracteres"
        return True, ""
    
    @staticmethod
    def validate_numeric(value: str, field_name: str) -> Tuple[bool, str]:
        """
        Validar que sea numérico
        """
        if value and not value.replace('.', '', 1).isdigit():
            return False, f"{field_name} debe ser un número"
        return True, ""
    
    @staticmethod
    def validate_age(birth_date: date, min_age: int = 0, max_age: int = 120) -> Tuple[bool, str]:
        """
        Validar rango de edad
        """
        today = datetime.now().date()
        age = today.year - birth_date.year - (
            (today.month, today.day) < (birth_date.month, birth_date.day)
        )
        
        if age < min_age:
            return False, f"La edad mínima es {min_age} años"
        if age > max_age:
            return False, f"La edad máxima es {max_age} años"
        
        return True, ""