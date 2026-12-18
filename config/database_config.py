"""
Configuración de base de datos
"""
import json
from pathlib import Path
from typing import Dict, Any

class DatabaseConfig:
    """Manejo de configuración de base de datos"""
    
    def __init__(self, config_file: str = "database_config.json"):
        self.config_file = Path(config_file)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Cargar configuración desde archivo JSON"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass
        
        # Configuración por defecto
        return {
            "database": {
                "host": "localhost",
                "port": 3306,
                "user": "dental_user",
                "password": "Ct990403!",
                "database": "dental_clinic_db",
                "charset": "utf8mb4"
            }
        }
    
    def save_config(self, config: Dict[str, Any]):
        """Guardar configuración en archivo"""
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=4)
        self.config = config
    
    def get_connection_string(self, password: str = None) -> str:
        """Obtener string de conexión SQLAlchemy"""
        db = self.config["database"]
        
        if password:
            db["password"] = password
        
        return (
            f"mysql+mysqlconnector://{db['user']}:{db['password']}@"
            f"{db['host']}:{db['port']}/{db['database']}?"
            f"charset={db['charset']}"
        )
    
    def is_configured(self) -> bool:
        """Verificar si la configuración está completa"""
        db = self.config.get("database", {})
        return all(key in db for key in ['host', 'port', 'user', 'password', 'database']) and db['password']