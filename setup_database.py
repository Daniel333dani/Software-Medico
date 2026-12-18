# setup_database.py
"""
Script para configurar la base de datos inicial
"""
import sys
import os
import logging
import sqlite3  

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Añadir el directorio al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def setup_database():
    """Configura y verifica la base de datos"""
    logger.info("Configurando base de datos...")
    try:
        db_file = "dental_system.db"
        db_exists = os.path.exists(db_file)
        
        # Conectar a la base de datos
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Verificar si la tabla pacientes existe
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='pacientes'")
        tabla_existe = cursor.fetchone() is not None
        
        if not tabla_existe:
            logger.info(f"Creando tabla 'pacientes'...")
            
            # Crear tabla de pacientes
            cursor.execute('''
                CREATE TABLE pacientes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL,
                    apellido TEXT NOT NULL,
                    cedula TEXT UNIQUE,
                    fecha_nacimiento TEXT,
                    telefono TEXT,
                    email TEXT,
                    direccion TEXT,
                    fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP,
                    notas TEXT
                )
            ''')
            
            # Crear tabla de citas - ¡DEBE COINCIDIR CON MAIN.PY!
            cursor.execute('''
                CREATE TABLE citas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paciente_id INTEGER NOT NULL,
                    fecha TEXT NOT NULL,
                    hora TEXT NOT NULL,
                    tipo_cita TEXT DEFAULT 'Consulta',
                    duracion INTEGER DEFAULT 30,
                    estado TEXT DEFAULT 'programada',
                    dentista TEXT,
                    procedimiento TEXT,
                    notas TEXT,
                    FOREIGN KEY (paciente_id) REFERENCES pacientes(id)
                )
            ''')
            
            # Insertar algunos datos de ejemplo
            pacientes_ejemplo = [
                ('Juan', 'Pérez', '12345678', '1985-05-15', '555-0101', 'juan@email.com', 'Calle 123', 'Paciente regular'),
                ('María', 'González', '87654321', '1990-08-22', '555-0102', 'maria@email.com', 'Avenida 456', 'Alérgica a penicilina'),
                ('Carlos', 'Rodríguez', '11223344', '1978-12-10', '555-0103', 'carlos@email.com', 'Carrera 789', 'Requiere atención especial')
            ]
            
            for paciente in pacientes_ejemplo:
                cursor.execute('''
                    INSERT INTO pacientes (nombre, apellido, cedula, fecha_nacimiento, telefono, email, direccion, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', paciente)
            
            conn.commit()
            logger.info("Tablas creadas con datos de ejemplo")
        else:
            logger.info("La tabla 'pacientes' ya existe")
            # Verificar y actualizar tabla citas si es necesario
            actualizar_tabla_citas(conn, cursor)
        
        conn.close()
        logger.info(f"Base de datos SQLite configurada: {db_file}")
        return True
        
    except Exception as e:
        logger.error(f"Error configurando base de datos: {e}")
        return False

def actualizar_tabla_citas(conn, cursor):
    """Agregar columnas faltantes a la tabla citas si es necesario"""
    try:
        # Verificar qué columnas existen en citas
        cursor.execute("PRAGMA table_info(citas)")
        columnas = [col[1] for col in cursor.fetchall()]
        
        # Columnas que deberían existir según main.py
        columnas_requeridas = ['tipo_cita', 'duracion', 'dentista', 'procedimiento']
        
        for columna in columnas_requeridas:
            if columna not in columnas:
                logger.info(f"Agregando columna faltante: {columna}")
                if columna == 'tipo_cita':
                    cursor.execute(f"ALTER TABLE citas ADD COLUMN {columna} TEXT DEFAULT 'Consulta'")
                elif columna == 'duracion':
                    cursor.execute(f"ALTER TABLE citas ADD COLUMN {columna} INTEGER DEFAULT 30")
                else:
                    cursor.execute(f"ALTER TABLE citas ADD COLUMN {columna} TEXT")
        
        conn.commit()
        logger.info("Tabla citas verificada/actualizada")
        return True
    except Exception as e:
        logger.error(f"Error actualizando tabla citas: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("CONFIGURADOR DE BASE DE DATOS - SISTEMA DENTAL")
    print("=" * 50)
    
    if setup_database():
        print("\n" + "=" * 50)
        print("Base de datos configurada exitosamente!")
        print("=" * 50)
        sys.exit(0)
    else:
        print("\n" + "=" * 50)
        print("Error configurando base de datos")
        print("=" * 50)
        sys.exit(1)