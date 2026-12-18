# test_patient_form.py
"""
Script para probar el formulario de pacientes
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
    
    # Configurar conexión a base de datos
    conn_mgr = ConnectionManager()
    session = conn_mgr.get_session()
    
    # Probar formulario en modo creación
    form = PatientForm(session)
    form.show()
    
    # O para probar en modo edición:
    # from database.models import Patient
    # patient = session.query(Patient).first()
    # if patient:
    #     form = PatientForm(session, patient)
    #     form.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    test_patient_form()