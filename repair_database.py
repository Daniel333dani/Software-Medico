"""
Script para reparar la base de datos
"""
import sqlite3
import os

def repair_database():
    print("Reparando base de datos...")
    
    # Eliminar base de datos corrupta si existe
    if os.path.exists("dental_system.db"):
        os.remove("dental_system.db")
        print("Base de datos corrupta eliminada")
    
    # Crear nueva base de datos
    conn = sqlite3.connect("dental_system.db")
    cursor = conn.cursor()
    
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
    
    # Crear tabla de citas
    cursor.execute('''
        CREATE TABLE citas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            motivo TEXT,
            estado TEXT DEFAULT 'programada',
            FOREIGN KEY (paciente_id) REFERENCES pacientes(id)
        )
    ''')
    
    # Insertar datos de ejemplo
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
    conn.close()
    
    print("✓ Base de datos reparada exitosamente")
    print("✓ 3 pacientes de ejemplo agregados")

if __name__ == "__main__":
    repair_database()