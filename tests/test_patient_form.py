"""
Pruebas del formulario de pacientes
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from PyQt5.QtWidgets import QApplication
from database.connection_manager import ConnectionManager
from gui.patient_form import PatientForm

def test_patient_form():
    """Probar formulario de pacientes"""
    app = QApplication(sys.argv)
    
    # Intentar conectar a la base de datos
    try:
        conn_mgr = ConnectionManager()
        session = conn_mgr.get_session()
        
        print("✅ Conexión a base de datos exitosa")
        
        # Crear formulario en modo creación
        form = PatientForm(session)
        form.show()
        
        # Ejecutar aplicación
        sys.exit(app.exec_())
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\n⚠️  Configura primero la base de datos:")
        print("1. Instala MySQL y crea una base de datos")
        print("2. Configura las credenciales en database_config.json")
        print("3. Instala las dependencias: pip install -r requirements.txt")

if __name__ == "__main__":
    test_patient_form()