"""
Funciones auxiliares para el sistema dental
"""
import re
from datetime import datetime, date
from typing import Optional, Union, List
import random
import string
import os

def calculate_age(birth_date: date) -> int:
    """
    Calcular edad a partir de fecha de nacimiento
    """
    try:
        today = date.today()
        age = today.year - birth_date.year - (
            (today.month, today.day) < (birth_date.month, birth_date.day)
        )
        return max(0, age)
    except Exception:
        return 0

def format_phone(phone: str) -> Optional[str]:
    """
    Formatear número de teléfono a 10 dígitos
    """
    if not phone:
        return None
    
    # Extraer solo dígitos
    digits = re.sub(r'[^\d]', '', phone)
    
    # Validar longitud
    if len(digits) != 10:
        return None
    
    return digits

def format_currency(amount: Union[float, int, str]) -> str:
    """
    Formatear cantidad como moneda mexicana
    """
    try:
        if isinstance(amount, str):
            amount = float(amount.replace(',', ''))
        return f"${amount:,.2f}"
    except (ValueError, TypeError):
        return "$0.00"

def parse_date(date_str: str, format: str = "%Y-%m-%d") -> Optional[date]:
    """
    Parsear string a fecha
    """
    try:
        return datetime.strptime(date_str, format).date()
    except (ValueError, TypeError):
        return None

def format_date(date_obj: date, format: str = "%d/%m/%Y") -> str:
    """
    Formatear fecha a string
    """
    try:
        return date_obj.strftime(format)
    except (AttributeError, ValueError):
        return ""

def safe_int(value: any, default: int = 0) -> int:
    """
    Convertir valor a int de forma segura
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def safe_float(value: any, default: float = 0.0) -> float:
    """
    Convertir valor a float de forma segura
    """
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def truncate_text(text: str, max_length: int = 100, ellipsis: str = "...") -> str:
    """
    Truncar texto a longitud máxima
    """
    if not text:
        return ""
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(ellipsis)] + ellipsis

def generate_random_password(length: int = 8) -> str:
    """
    Generar contraseña aleatoria
    """
    characters = string.ascii_letters + string.digits + "!@#$%&"
    return ''.join(random.choice(characters) for _ in range(length))

def sanitize_filename(filename: str) -> str:
    """
    Sanitizar nombre de archivo
    """
    # Caracteres no permitidos
    invalid_chars = '<>:"/\\|?*'
    
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limitar longitud
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        name = name[:250 - len(ext)]
        filename = f"{name}.{ext}" if ext else name
    
    return filename

def generate_record_number(prefix: str = "DC") -> str:
    """
    Generar número de expediente único
    """
    now = datetime.now()
    year = now.strftime("%Y")
    month = now.strftime("%m")
    day = now.strftime("%d")
    random_part = random.randint(1000, 9999)
    
    return f"{prefix}-{year}{month}{day}-{random_part}"

def validate_email_domain(email: str, allowed_domains: List[str] = None) -> bool:
    """
    Validar dominio de email
    """
    if not email:
        return True
    
    try:
        domain = email.split('@')[1]
        if allowed_domains:
            return domain in allowed_domains
        return True
    except IndexError:
        return False

def get_age_group(age: int) -> str:
    """
    Obtener grupo de edad
    """
    if age < 13:
        return "Niño"
    elif age < 20:
        return "Adolescente"
    elif age < 40:
        return "Adulto Joven"
    elif age < 60:
        return "Adulto"
    else:
        return "Adulto Mayor"

def format_duration(minutes: int) -> str:
    """
    Formatear duración en minutos a texto
    """
    if minutes < 60:
        return f"{minutes} min"
    
    hours = minutes // 60
    mins = minutes % 60
    
    if mins == 0:
        return f"{hours} h"
    else:
        return f"{hours} h {mins} min"