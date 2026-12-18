"""
Ventana principal del sistema dental - Versión completa
"""
import sys
import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QTabWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QLineEdit, QMessageBox,
    QGroupBox, QFormLayout, QDateEdit, QTextEdit, QComboBox,
    QStatusBar, QMenuBar, QMenu, QAction, QSplitter, QFrame,
    QToolBar, QFileDialog, QDialog, QDialogButtonBox
)
from PyQt5.QtCore import Qt, QDate, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QIcon, QPalette, QColor, QPixmap
import sqlite3
import logging

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    """Ventana principal del sistema dental"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Historias Clínicas Dentales v1.0")
        self.setGeometry(100, 50, 1400, 800)
        
        # Variables
        self.conn = None
        self.current_patient_id = None
        
        # Configurar interfaz
        self._setup_database()
        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_statusbar()
        
        # Cargar datos iniciales
        self._load_patients()
        self._load_today_appointments()
        
        # Actualizar hora cada segundo
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_time)
        self.timer.start(1000)
        
    def _setup_database(self):
        """Conectar a la base de datos"""
        try:
            self.conn = sqlite3.connect("dental_system.db")
            logger.info("Conectado a la base de datos")
        except Exception as e:
            logger.error(f"Error conectando a la base de datos: {e}")
            QMessageBox.critical(self, "Error", f"No se pudo conectar a la base de datos:\n{str(e)}")
            
    def _setup_ui(self):
        """Configurar la interfaz principal"""
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principal
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Panel izquierdo (30% ancho)
        left_panel = self._create_left_panel()
        main_layout.addWidget(left_panel, 30)
        
        # Separador
        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator)
        
        # Panel derecho (70% ancho)
        right_panel = self._create_right_panel()
        main_layout.addWidget(right_panel, 70)
        
    def _create_left_panel(self):
        """Crear panel izquierdo con lista de pacientes"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # Título
        title = QLabel("📋 PACIENTES")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        layout.addWidget(title)
        
        # Barra de búsqueda
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar paciente...")
        self.search_input.textChanged.connect(self._filter_patients)
        search_layout.addWidget(self.search_input)
        
        btn_search = QPushButton("🔍")
        btn_search.setToolTip("Buscar")
        btn_search.clicked.connect(self._search_patient)
        search_layout.addWidget(btn_search)
        layout.addLayout(search_layout)
        
        # Tabla de pacientes
        self.patients_table = QTableWidget()
        self.patients_table.setColumnCount(3)
        self.patients_table.setHorizontalHeaderLabels(["ID", "Nombre", "Teléfono"])
        self.patients_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.patients_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.patients_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.patients_table.cellDoubleClicked.connect(self._load_patient_details)
        self.patients_table.setMinimumHeight(300)
        layout.addWidget(self.patients_table)
        
        # Botones de pacientes
        btn_layout = QHBoxLayout()
        
        btn_new = QPushButton("➕ Nuevo Paciente")
        btn_new.clicked.connect(self._new_patient)
        btn_layout.addWidget(btn_new)
        
        btn_edit = QPushButton("✏️ Editar")
        btn_edit.clicked.connect(self._edit_patient)
        btn_layout.addWidget(btn_edit)
        
        btn_delete = QPushButton("🗑️ Eliminar")
        btn_delete.clicked.connect(self._delete_patient)
        btn_layout.addWidget(btn_delete)
        
        layout.addLayout(btn_layout)
        
        # Sección de citas de hoy
        today_label = QLabel(f"📅 CITAS DE HOY - {datetime.now().strftime('%d/%m/%Y')}")
        today_label.setFont(QFont("Arial", 12, QFont.Bold))
        today_label.setStyleSheet("color: #2980b9; margin-top: 20px;")
        layout.addWidget(today_label)
        
        self.today_appointments = QTableWidget()
        self.today_appointments.setColumnCount(3)
        self.today_appointments.setHorizontalHeaderLabels(["Hora", "Paciente", "Motivo"])
        self.today_appointments.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.today_appointments.setMaximumHeight(150)
        layout.addWidget(self.today_appointments)
        
        panel.setLayout(layout)
        return panel
        
    def _create_right_panel(self):
        """Crear panel derecho con pestañas principales"""
        panel = QTabWidget()
        panel.setTabPosition(QTabWidget.North)
        
        # Pestaña 1: Información del paciente
        tab1 = self._create_patient_tab()
        panel.addTab(tab1, "👤 Información del Paciente")
        
        # Pestaña 2: Historial clínico
        tab2 = self._create_history_tab()
        panel.addTab(tab2, "📋 Historial Clínico")
        
        # Pestaña 3: Tratamientos
        tab3 = self._create_treatments_tab()
        panel.addTab(tab3, "🦷 Tratamientos")
        
        # Pestaña 4: Citas
        tab4 = self._create_appointments_tab()
        panel.addTab(tab4, "📅 Citas")
        
        # Pestaña 5: Facturación
        tab5 = self._create_billing_tab()
        panel.addTab(tab5, "💰 Facturación")
        
        return panel
        
    def _create_patient_tab(self):
        """Crear pestaña de información del paciente"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Grupo de datos personales
        personal_group = QGroupBox("Datos Personales")
        personal_layout = QFormLayout()
        
        self.patient_name = QLineEdit()
        self.patient_cedula = QLineEdit()
        self.patient_birthdate = QDateEdit()
        self.patient_birthdate.setCalendarPopup(True)
        self.patient_birthdate.setDate(QDate(1990, 1, 1))
        self.patient_phone = QLineEdit()
        self.patient_email = QLineEdit()
        self.patient_address = QTextEdit()
        self.patient_address.setMaximumHeight(80)
        
        personal_layout.addRow("Nombre completo:", self.patient_name)
        personal_layout.addRow("Cédula/RUT:", self.patient_cedula)
        personal_layout.addRow("Fecha de nacimiento:", self.patient_birthdate)
        personal_layout.addRow("Teléfono:", self.patient_phone)
        personal_layout.addRow("Email:", self.patient_email)
        personal_layout.addRow("Dirección:", self.patient_address)
        
        personal_group.setLayout(personal_layout)
        layout.addWidget(personal_group)
        
        # Grupo de datos médicos
        medical_group = QGroupBox("Datos Médicos")
        medical_layout = QFormLayout()
        
        self.patient_allergies = QTextEdit()
        self.patient_allergies.setMaximumHeight(60)
        self.patient_medications = QTextEdit()
        self.patient_medications.setMaximumHeight(60)
        self.patient_conditions = QTextEdit()
        self.patient_conditions.setMaximumHeight(60)
        
        medical_layout.addRow("Alergias:", self.patient_allergies)
        medical_layout.addRow("Medicamentos actuales:", self.patient_medications)
        medical_layout.addRow("Condiciones médicas:", self.patient_conditions)
        
        medical_group.setLayout(medical_layout)
        layout.addWidget(medical_group)
        
        # Grupo de observaciones
        notes_group = QGroupBox("Observaciones")
        notes_layout = QVBoxLayout()
        self.patient_notes = QTextEdit()
        self.patient_notes.setMaximumHeight(100)
        notes_layout.addWidget(self.patient_notes)
        notes_group.setLayout(notes_layout)
        layout.addWidget(notes_group)
        
        # Botones de guardar/cancelar
        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("💾 Guardar Cambios")
        self.btn_save.clicked.connect(self._save_patient)
        self.btn_save.setEnabled(False)
        self.btn_cancel = QPushButton("❌ Cancelar")
        self.btn_cancel.clicked.connect(self._clear_patient_form)
        self.btn_cancel.setEnabled(False)
        
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _create_history_tab(self):
        """Crear pestaña de historial clínico"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Tabla de visitas
        self.visits_table = QTableWidget()
        self.visits_table.setColumnCount(5)
        self.visits_table.setHorizontalHeaderLabels(["Fecha", "Motivo", "Diagnóstico", "Tratamiento", "Doctor"])
        self.visits_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        
        layout.addWidget(self.visits_table)
        
        # Botones
        btn_layout = QHBoxLayout()
        btn_new_visit = QPushButton("➕ Nueva Visita")
        btn_new_visit.clicked.connect(self._new_visit)
        btn_edit_visit = QPushButton("✏️ Editar Visita")
        btn_edit_visit.clicked.connect(self._edit_visit)
        
        btn_layout.addWidget(btn_new_visit)
        btn_layout.addWidget(btn_edit_visit)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        widget.setLayout(layout)
        return widget
        
    def _create_treatments_tab(self):
        """Crear pestaña de tratamientos"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Tabla de tratamientos
        self.treatments_table = QTableWidget()
        self.treatments_table.setColumnCount(6)
        self.treatments_table.setHorizontalHeaderLabels(["Fecha", "Diente", "Tratamiento", "Costo", "Estado", "Notas"])
        
        layout.addWidget(self.treatments_table)
        
        # Botones
        btn_layout = QHBoxLayout()
        btn_new_treatment = QPushButton("➕ Nuevo Tratamiento")
        btn_new_treatment.clicked.connect(self._new_treatment)
        
        btn_layout.addWidget(btn_new_treatment)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        widget.setLayout(layout)
        return widget
        
    def _create_appointments_tab(self):
        """Crear pestaña de citas"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Calendario y lista de citas
        self.appointments_table = QTableWidget()
        self.appointments_table.setColumnCount(5)
        self.appointments_table.setHorizontalHeaderLabels(["Fecha", "Hora", "Paciente", "Motivo", "Estado"])
        
        layout.addWidget(self.appointments_table)
        
        # Botones
        btn_layout = QHBoxLayout()
        btn_new_appointment = QPushButton("➕ Nueva Cita")
        btn_new_appointment.clicked.connect(self._new_appointment)
        btn_cancel_appointment = QPushButton("❌ Cancelar Cita")
        btn_cancel_appointment.clicked.connect(self._cancel_appointment)
        
        btn_layout.addWidget(btn_new_appointment)
        btn_layout.addWidget(btn_cancel_appointment)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        widget.setLayout(layout)
        return widget
        
    def _create_billing_tab(self):
        """Crear pestaña de facturación"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Información de facturación
        billing_label = QLabel("Módulo de Facturación - En desarrollo")
        billing_label.setAlignment(Qt.AlignCenter)
        billing_label.setFont(QFont("Arial", 16))
        
        layout.addWidget(billing_label)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _setup_menu(self):
        """Configurar barra de menú"""
        menubar = self.menuBar()
        
        # Menú Archivo
        file_menu = menubar.addMenu("📁 Archivo")
        
        new_action = QAction("Nuevo Paciente", self)
        new_action.triggered.connect(self._new_patient)
        file_menu.addAction(new_action)
        
        export_action = QAction("Exportar Datos", self)
        export_action.triggered.connect(self._export_data)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Salir", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Menú Herramientas
        tools_menu = menubar.addMenu("🛠️ Herramientas")
        
        backup_action = QAction("Crear Backup", self)
        backup_action.triggered.connect(self._create_backup)
        tools_menu.addAction(backup_action)
        
        restore_action = QAction("Restaurar Backup", self)
        restore_action.triggered.connect(self._restore_backup)
        tools_menu.addAction(restore_action)
        
        # Menú Ayuda
        help_menu = menubar.addMenu("❓ Ayuda")
        
        about_action = QAction("Acerca de", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        
    def _setup_toolbar(self):
        """Configurar barra de herramientas"""
        toolbar = QToolBar("Herramientas principales")
        self.addToolBar(toolbar)
        
        # Botones de la toolbar
        toolbar.addAction("➕ Nuevo", self._new_patient)
        toolbar.addAction("💾 Guardar", self._save_patient)
        toolbar.addAction("📅 Nueva Cita", self._new_appointment)
        toolbar.addSeparator()
        toolbar.addAction("🖨️ Imprimir", self._print_report)
        toolbar.addAction("📊 Reportes", self._show_reports)
        
    def _setup_statusbar(self):
        """Configurar barra de estado"""
        self.statusBar().showMessage("Listo")
        
        # Contador de pacientes
        self.patient_count_label = QLabel("Pacientes: 0")
        self.statusBar().addPermanentWidget(self.patient_count_label)
        
        # Hora actual
        self.time_label = QLabel()
        self.statusBar().addPermanentWidget(self.time_label)
        self._update_time()
        
    def _update_time(self):
        """Actualizar hora en la barra de estado"""
        current_time = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        self.time_label.setText(f"🕒 {current_time}")
        
    def _load_patients(self):
        """Cargar lista de pacientes desde la base de datos"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT id, nombre, telefono FROM pacientes ORDER BY nombre")
            patients = cursor.fetchall()
            
            self.patients_table.setRowCount(len(patients))
            for row, patient in enumerate(patients):
                self.patients_table.setItem(row, 0, QTableWidgetItem(str(patient[0])))
                self.patients_table.setItem(row, 1, QTableWidgetItem(patient[1]))
                self.patients_table.setItem(row, 2, QTableWidgetItem(patient[2] if patient[2] else ""))
            
            self.patient_count_label.setText(f"Pacientes: {len(patients)}")
            
        except Exception as e:
            logger.error(f"Error cargando pacientes: {e}")
            
    def _load_today_appointments(self):
        """Cargar citas de hoy"""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT a.hora, p.nombre, a.motivo 
                FROM citas a 
                JOIN pacientes p ON a.paciente_id = p.id 
                WHERE a.fecha = ? 
                ORDER BY a.hora
            """, (today,))
            
            appointments = cursor.fetchall()
            
            self.today_appointments.setRowCount(len(appointments))
            for row, appt in enumerate(appointments):
                self.today_appointments.setItem(row, 0, QTableWidgetItem(appt[0]))
                self.today_appointments.setItem(row, 1, QTableWidgetItem(appt[1]))
                self.today_appointments.setItem(row, 2, QTableWidgetItem(appt[2] if appt[2] else ""))
                
        except Exception as e:
            logger.error(f"Error cargando citas de hoy: {e}")
            
    def _filter_patients(self):
        """Filtrar pacientes según búsqueda"""
        search_text = self.search_input.text().lower()
        for row in range(self.patients_table.rowCount()):
            name_item = self.patients_table.item(row, 1)
            if name_item:
                match = search_text in name_item.text().lower()
                self.patients_table.setRowHidden(row, not match)
                
    def _search_patient(self):
        """Buscar paciente específico"""
        search_text = self.search_input.text().strip()
        if not search_text:
            return
            
        for row in range(self.patients_table.rowCount()):
            for col in range(self.patients_table.columnCount()):
                item = self.patients_table.item(row, col)
                if item and search_text.lower() in item.text().lower():
                    self.patients_table.selectRow(row)
                    self._load_patient_details(row, 0)
                    return
                    
        QMessageBox.information(self, "No encontrado", f"No se encontró paciente con '{search_text}'")
        
    def _load_patient_details(self, row, column):
        """Cargar detalles del paciente seleccionado"""
        patient_id = self.patients_table.item(row, 0).text()
        self.current_patient_id = patient_id
        
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM pacientes WHERE id = ?", (patient_id,))
            patient = cursor.fetchone()
            
            if patient:
                # Llenar formulario
                self.patient_name.setText(patient[1] if patient[1] else "")
                self.patient_cedula.setText(patient[2] if patient[2] else "")
                
                if patient[3]:
                    birth_date = datetime.strptime(patient[3], "%Y-%m-%d")
                    self.patient_birthdate.setDate(QDate(birth_date.year, birth_date.month, birth_date.day))
                
                self.patient_phone.setText(patient[4] if patient[4] else "")
                self.patient_email.setText(patient[5] if patient[5] else "")
                self.patient_address.setText(patient[6] if patient[6] else "")
                
                # Habilitar botones de guardar/cancelar
                self.btn_save.setEnabled(True)
                self.btn_cancel.setEnabled(True)
                
                # Actualizar otras pestañas
                self._load_patient_history(patient_id)
                self._load_patient_treatments(patient_id)
                self._load_patient_appointments(patient_id)
                
                self.statusBar().showMessage(f"Cargado paciente: {patient[1]}")
                
        except Exception as e:
            logger.error(f"Error cargando detalles del paciente: {e}")
            
    def _load_patient_history(self, patient_id):
        """Cargar historial del paciente"""
        # Implementar según estructura de la base de datos
        pass
        
    def _load_patient_treatments(self, patient_id):
        """Cargar tratamientos del paciente"""
        # Implementar según estructura de la base de datos
        pass
        
    def _load_patient_appointments(self, patient_id):
        """Cargar citas del paciente"""
        # Implementar según estructura de la base de datos
        pass
        
    def _new_patient(self):
        """Crear nuevo paciente"""
        self._clear_patient_form()
        self.current_patient_id = None
        self.btn_save.setEnabled(True)
        self.btn_cancel.setEnabled(True)
        self.statusBar().showMessage("Creando nuevo paciente...")
        
    def _clear_patient_form(self):
        """Limpiar formulario de paciente"""
        self.patient_name.clear()
        self.patient_cedula.clear()
        self.patient_birthdate.setDate(QDate(1990, 1, 1))
        self.patient_phone.clear()
        self.patient_email.clear()
        self.patient_address.clear()
        self.patient_allergies.clear()
        self.patient_medications.clear()
        self.patient_conditions.clear()
        self.patient_notes.clear()
        
        self.btn_save.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.current_patient_id = None
        
    def _save_patient(self):
        """Guardar paciente en la base de datos"""
        # Validar campos obligatorios
        if not self.patient_name.text().strip():
            QMessageBox.warning(self, "Validación", "El nombre es obligatorio")
            return
            
        try:
            cursor = self.conn.cursor()
            
            if self.current_patient_id:
                # Actualizar paciente existente
                cursor.execute("""
                    UPDATE pacientes SET 
                    nombre = ?, cedula = ?, fecha_nacimiento = ?, 
                    telefono = ?, email = ?, direccion = ?
                    WHERE id = ?
                """, (
                    self.patient_name.text(),
                    self.patient_cedula.text(),
                    self.patient_birthdate.date().toString("yyyy-MM-dd"),
                    self.patient_phone.text(),
                    self.patient_email.text(),
                    self.patient_address.toPlainText(),
                    self.current_patient_id
                ))
                message = "Paciente actualizado correctamente"
            else:
                # Insertar nuevo paciente
                cursor.execute("""
                    INSERT INTO pacientes 
                    (nombre, cedula, fecha_nacimiento, telefono, email, direccion, fecha_registro) 
                    VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                """, (
                    self.patient_name.text(),
                    self.patient_cedula.text(),
                    self.patient_birthdate.date().toString("yyyy-MM-dd"),
                    self.patient_phone.text(),
                    self.patient_email.text(),
                    self.patient_address.toPlainText()
                ))
                message = "Paciente guardado correctamente"
                self.current_patient_id = cursor.lastrowid
                
            self.conn.commit()
            
            # Actualizar lista de pacientes
            self._load_patients()
            
            QMessageBox.information(self, "Éxito", message)
            self.statusBar().showMessage(message)
            
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Error", "Ya existe un paciente con esa cédula/RUT")
        except Exception as e:
            logger.error(f"Error guardando paciente: {e}")
            QMessageBox.critical(self, "Error", f"No se pudo guardar el paciente:\n{str(e)}")
            
    def _edit_patient(self):
        """Editar paciente seleccionado"""
        selected_rows = self.patients_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar", "Seleccione un paciente para editar")
            return
            
        row = selected_rows[0].row()
        self._load_patient_details(row, 0)
        
    def _delete_patient(self):
        """Eliminar paciente seleccionado"""
        selected_rows = self.patients_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar", "Seleccione un paciente para eliminar")
            return
            
        row = selected_rows[0].row()
        patient_id = self.patients_table.item(row, 0).text()
        patient_name = self.patients_table.item(row, 1).text()
        
        reply = QMessageBox.question(
            self, "Confirmar eliminación",
            f"¿Está seguro de eliminar al paciente:\n\n{patient_name}?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                cursor = self.conn.cursor()
                cursor.execute("DELETE FROM pacientes WHERE id = ?", (patient_id,))
                self.conn.commit()
                
                self._load_patients()
                self._clear_patient_form()
                
                QMessageBox.information(self, "Éxito", "Paciente eliminado correctamente")
                
            except Exception as e:
                logger.error(f"Error eliminando paciente: {e}")
                QMessageBox.critical(self, "Error", f"No se pudo eliminar el paciente:\n{str(e)}")
                
    # Métodos para otras funcionalidades (implementación básica)
    
    def _new_appointment(self):
        QMessageBox.information(self, "Nueva Cita", "Funcionalidad en desarrollo")
        
    def _new_visit(self):
        QMessageBox.information(self, "Nueva Visita", "Funcionalidad en desarrollo")
        
    def _new_treatment(self):
        QMessageBox.information(self, "Nuevo Tratamiento", "Funcionalidad en desarrollo")
        
    def _edit_visit(self):
        QMessageBox.information(self, "Editar Visita", "Funcionalidad en desarrollo")
        
    def _cancel_appointment(self):
        QMessageBox.information(self, "Cancelar Cita", "Funcionalidad en desarrollo")
        
    def _export_data(self):
        QMessageBox.information(self, "Exportar", "Funcionalidad en desarrollo")
        
    def _create_backup(self):
        QMessageBox.information(self, "Backup", "Funcionalidad en desarrollo")
        
    def _restore_backup(self):
        QMessageBox.information(self, "Restaurar", "Funcionalidad en desarrollo")
        
    def _print_report(self):
        QMessageBox.information(self, "Imprimir", "Funcionalidad en desarrollo")
        
    def _show_reports(self):
        QMessageBox.information(self, "Reportes", "Funcionalidad en desarrollo")
        
    def _show_about(self):
        about_text = """
        <h2>Sistema de Historias Clínicas Dentales</h2>
        <p><b>Versión:</b> 1.0.0</p>
        <p><b>Desarrollado por:</b> [Tu Nombre]</p>
        <p><b>Contacto:</b> contacto@tudominio.com</p>
        <hr>
        <p>Sistema para gestión integral de clínica dental.</p>
        <p>© 2024 - Todos los derechos reservados.</p>
        """
        QMessageBox.about(self, "Acerca de", about_text)
        
    def closeEvent(self, event):
        """Manejar cierre de la aplicación"""
        if self.conn:
            self.conn.close()
            logger.info("Conexión a base de datos cerrada")
            
        event.accept()


# Función para ejecutar la aplicación
def main():
    """Punto de entrada para la ventana principal"""
    from PyQt5.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Estilo moderno
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()