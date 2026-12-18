# database/connection_manager.py (versión SQLite)
"""
Gestor de conexiones a base de datos - Versión SQLite
"""
import os
import logging
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Gestor de conexiones a la base de datos"""
    
    def __init__(self):
        """Inicializa el gestor de conexiones"""
        self.engine = None
        self.Session = None
        self._setup_engine()
        
    def _setup_engine(self):
        """Configura el engine de SQLAlchemy"""
        try:
            # Usar SQLite por defecto
            connection_string = "sqlite:///dental_system.db"
            
            logger.info(f"Conectando a: {connection_string}")
            
            # Crear engine con configuraciones para SQLite
            self.engine = create_engine(
                connection_string,
                echo=False,  # Cambiar a True para debug
                pool_pre_ping=True,
                connect_args={
                    'check_same_thread': False,  # Para uso con threads
                    'timeout': 30
                }
            )
            
            # Configurar sesión
            self.Session = scoped_session(
                sessionmaker(
                    autocommit=False,
                    autoflush=False,
                    bind=self.engine
                )
            )
            
            logger.info("Engine configurado correctamente")
            
        except Exception as e:
            logger.error(f"Error configurando engine: {e}")
            raise
            
    def get_session(self):
        """
        Obtiene una nueva sesión de base de datos
        
        Returns:
            sqlalchemy.orm.Session: Sesión de base de datos
        """
        if not self.Session:
            self._setup_engine()
        return self.Session()
        
    def create_tables(self, Base):
        """
        Crea todas las tablas en la base de datos
        
        Args:
            Base: Base de declaraciones SQLAlchemy
        """
        try:
            logger.info("Creando tablas...")
            Base.metadata.create_all(bind=self.engine)
            logger.info("Tablas creadas correctamente")
            return True
        except Exception as e:
            logger.error(f"Error creando tablas: {e}")
            return False
            
    def test_connection(self):
        """
        Prueba la conexión a la base de datos SQLite

        Returns:
            bool: True si la conexión es exitosa
        """
        try:
            # Para SQLite, probamos la conexión de manera diferente
            with self.engine.connect() as conn:
                # SQLite necesita usar text() para queries
                from sqlalchemy import text
                result = conn.execute(text("SELECT 1"))
            return result.scalar() == 1
        except Exception as e:
            logger.error(f"Error probando conexión: {e}")
            return False
        
    def backup_database(self, backup_dir="backups"):
        """
        Crea un backup de la base de datos SQLite
        
        Args:
            backup_dir: Directorio para guardar backups
            
        Returns:
            str: Ruta del archivo de backup o None si falla
        """
        try:
            import shutil
            import datetime
            
            # Crear directorio de backups si no existe
            os.makedirs(backup_dir, exist_ok=True)
            
            # Nombre del archivo de backup
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(backup_dir, f"dental_system_backup_{timestamp}.db")
            
            # Copiar archivo SQLite
            shutil.copy2("dental_system.db", backup_file)
            
            logger.info(f"Backup creado: {backup_file}")
            return backup_file
            
        except Exception as e:
            logger.error(f"Error creando backup: {e}")
            return None

# Instancia global del gestor de conexiones
connection_manager = ConnectionManager()