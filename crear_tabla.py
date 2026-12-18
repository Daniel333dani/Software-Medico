import sqlite3

def crear_tabla_historial():
    conn = sqlite3.connect('dental_system.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS historial_clinico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER,
                fecha TEXT NOT NULL,
                tipo_consulta TEXT DEFAULT 'Consulta General',
                diagnostico TEXT,
                tratamiento TEXT,
                medicamentos TEXT,
                observaciones TEXT,
                recomendaciones TEXT,
                proxima_cita TEXT,
                dentista TEXT DEFAULT 'Dr. Principal',
                fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (paciente_id) REFERENCES pacientes(id)
            )
        ''')
        conn.commit()
        print("✅ Tabla 'historial_clinico' creada exitosamente")
        
        # Verificar que se creó
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='historial_clinico'")
        if cursor.fetchone():
            print("✅ Tabla verificada correctamente")
        else:
            print("❌ Error: No se pudo crear la tabla")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    crear_tabla_historial()