"""
Ventana principal COMPLETA del sistema dental
"""
import sys
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QTabWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QLineEdit, QMessageBox,
    QGroupBox, QFormLayout, QDateEdit, QTextEdit,
    QStatusBar, QMenuBar, QMenu, QAction, QFrame,
    QToolBar
)
from PyQt5.QtCore import Qt, QDate, QTimer
from PyQt5.QtGui import QFont
from datetime import datetime
import sqlite3

class MainWindow(QMainWindow):
    """Ventana principal completa con todas las funciones"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Historias Clínicas Dentales - v1.0")
        self.setGeometry(100, 50, 1400, 800)
        
        # Conectar a base de datos
        self.conn = sqlite3.connect("dental_system.db")
        
        # Configurar interfaz
        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_statusbar()
        
    def _setup_ui(self):
        """Configurar la interfaz principal"""
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principal
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # === PANEL IZQUIERDO (30%) ===
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Título pacientes
        pacientes_title = QLabel("📋 LISTA DE PACIENTES")
        pacientes_title.setFont(QFont("Arial", 14, QFont.Bold))
        pacientes_title.setAlignment(Qt.AlignCenter)
        pacientes_title.setStyleSheet("color: #2c3e50; padding: 10px;")
        left_layout.addWidget(pacientes_title)
        
        # Barra de búsqueda
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre...")
        search_layout.addWidget(self.search_input)
        
        btn_buscar = QPushButton("🔍 Buscar")
        search_layout.addWidget(btn_buscar)
        left_layout.addLayout(search_layout)
        
        # Tabla de pacientes
        self.patients_table = QTableWidget()
        self.patients_table.setColumnCount(3)
        self.patients_table.setHorizontalHeaderLabels(["ID", "Nombre", "Teléfono"])
        self.patients_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.patients_table.setMinimumHeight(300)
        left_layout.addWidget(self.patients_table)
        
        # Botones de pacientes
        patient_buttons = QHBoxLayout()
        
        btn_nuevo = QPushButton("➕ NUEVO PACIENTE")
        btn_nuevo.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 8px;")
        btn_nuevo.clicked.connect(self._new_patient)
        patient_buttons.addWidget(btn_nuevo)
        
        btn_editar = QPushButton("✏️ EDITAR")
        btn_editar.setStyleSheet("background-color: #3498db; color: white; padding: 8px;")
        btn_editar.clicked.connect(self._edit_patient)
        patient_buttons.addWidget(btn_editar)
        
        btn_eliminar = QPushButton("🗑️ ELIMINAR")
        btn_eliminar.setStyleSheet("background-color: #e74c3c; color: white; padding: 8px;")
        btn_eliminar.clicked.connect(self._delete_patient)
        patient_buttons.addWidget(btn_eliminar)
        
        left_layout.addLayout(patient_buttons)
        
        # Separador
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        left_layout.addWidget(separator)
        
        # Citas de hoy
        today_label = QLabel(f"📅 CITAS PARA HOY ({datetime.now().strftime('%d/%m/%Y')})")
        today_label.setFont(QFont("Arial", 12, QFont.Bold))
        today_label.setStyleSheet("color: #2980b9; margin-top: 10px;")
        left_layout.addWidget(today_label)
        
        self.today_table = QTableWidget()
        self.today_table.setColumnCount(3)
        self.today_table.setHorizontalHeaderLabels(["Hora", "Paciente", "Motivo"])
        self.today_table.setMaximumHeight(120)
        left_layout.addWidget(self.today_table)
        
        left_panel.setLayout(left_layout)
        main_layout.addWidget(left_panel, 30)
        
        # === SEPARADOR ===
        separator_vertical = QFrame()
        separator_vertical.setFrameShape(QFrame.VLine)
        separator_vertical.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator_vertical)
        
        # === PANEL DERECHO (70%) ===
        right_panel = QTabWidget()
        
        # Pestaña 1: Información del paciente
        tab1 = self._create_patient_tab()
        right_panel.addTab(tab1, "👤 INFORMACIÓN DEL PACIENTE")
        
        # Pestaña 2: Historial clínico
        tab2 = self._create_history_tab()
        right_panel.addTab(tab2, "📋 HISTORIAL CLÍNICO")
        
        # Pestaña 3: Citas
        tab3 = self._create_appointments_tab()
        right_panel.addTab(tab3, "📅 GESTIÓN DE CITAS")
        
        # Pestaña 4: Tratamientos
        tab4 = self._create_treatments_tab()
        right_panel.addTab(tab4, "🦷 TRATAMIENTOS")
        
        main_layout.addWidget(right_panel, 70)
        
    def _create_patient_tab(self):
        """Crear pestaña de información del paciente"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Grupo datos personales
        personal_group = QGroupBox("📝 DATOS PERSONALES")
        personal_layout = QFormLayout()
        
        self.patient_name = QLineEdit()
        self.patient_cedula = QLineEdit()
        self.patient_birthdate = QDateEdit()
        self.patient_birthdate.setCalendarPopup(True)
        self.patient_birthdate.setDate(QDate(1990, 1, 1))
        self.patient_phone = QLineEdit()
        self.patient_email = QLineEdit()
        self.patient_address = QTextEdit()
        self.patient_address.setMaximumHeight(60)
        
        personal_layout.addRow("Nombre completo:", self.patient_name)
        personal_layout.addRow("Cédula:", self.patient_cedula)
        personal_layout.addRow("Fecha nacimiento:", self.patient_birthdate)
        personal_layout.addRow("Teléfono:", self.patient_phone)
        personal_layout.addRow("Email:", self.patient_email)
        personal_layout.addRow("Dirección:", self.patient_address)
        
        personal_group.setLayout(personal_layout)
        layout.addWidget(personal_group)
        
        # Grupo datos médicos
        medical_group = QGroupBox("🏥 DATOS MÉDICOS")
        medical_layout = QFormLayout()
        
        self.patient_allergies = QTextEdit()
        self.patient_allergies.setMaximumHeight(50)
        self.patient_medications = QTextEdit()
        self.patient_medications.setMaximumHeight(50)
        
        medical_layout.addRow("Alergias:", self.patient_allergies)
        medical_layout.addRow("Medicamentos:", self.patient_medications)
        
        medical_group.setLayout(medical_layout)
        layout.addWidget(medical_group)
        
        # Botones guardar/cancelar
        button_layout = QHBoxLayout()
        
        self.btn_guardar = QPushButton("💾 GUARDAR PACIENTE")
        self.btn_guardar.setStyleSheet("background-color: #2ecc71; color: white; font-weight: bold; padding: 10px;")
        self.btn_guardar.clicked.connect(self._save_patient)
        
        self.btn_cancelar = QPushButton("❌ CANCELAR")
        self.btn_cancelar.setStyleSheet("background-color: #95a5a6; color: white; padding: 10px;")
        self.btn_cancelar.clicked.connect(self._clear_form)
        
        button_layout.addWidget(self.btn_guardar)
        button_layout.addWidget(self.btn_cancelar)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _create_history_tab(self):
        """Crear pestaña de historial clínico"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        label = QLabel("HISTORIAL CLÍNICO - En desarrollo")
        label.setAlignment(Qt.AlignCenter)
        label.setFont(QFont("Arial", 16))
        
        layout.addWidget(label)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _create_appointments_tab(self):
        """Crear pestaña de citas"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        label = QLabel("GESTIÓN DE CITAS - En desarrollo")
        label.setAlignment(Qt.AlignCenter)
        label.setFont(QFont("Arial", 16))
        
        layout.addWidget(label)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _create_treatments_tab(self):
        """Crear pestaña de tratamientos"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        label = QLabel("REGISTRO DE TRATAMIENTOS - En desarrollo")
        label.setAlignment(Qt.AlignCenter)
        label.setFont(QFont("Arial", 16))
        
        layout.addWidget(label)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _setup_menu(self):
        """Configurar barra de menú"""
        menubar = self.menuBar()
        
        # Menú Archivo
        file_menu = menubar.addMenu("📁 Archivo")
        
        new_patient = QAction("Nuevo Paciente", self)
        new_patient.triggered.connect(self._new_patient)
        file_menu.addAction(new_patient)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Salir", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Menú Herramientas
        tools_menu = menubar.addMenu("🛠️ Herramientas")
        
        backup_action = QAction("Crear Backup", self)
        tools_menu.addAction(backup_action)
        
        # Menú Ayuda
        help_menu = menubar.addMenu("❓ Ayuda")
        
        about_action = QAction("Acerca de", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        
    def _setup_toolbar(self):
        """Configurar barra de herramientas"""
        toolbar = QToolBar("Herramientas")
        self.addToolBar(toolbar)
        
        # Botones de toolbar
        toolbar.addAction("➕ Nuevo", self._new_patient)
        toolbar.addAction("💾 Guardar", self._save_patient)
        toolbar.addSeparator()
        toolbar.addAction("📅 Citas", self._show_appointments)
        toolbar.addAction("📊 Reportes", self._show_reports)
        
    def _setup_statusbar(self):
        """Configurar barra de estado"""
        self.statusBar().showMessage("Sistema listo")
        
        # Contador
        self.count_label = QLabel("Pacientes: 0")
        self.statusBar().addPermanentWidget(self.count_label)
        
        # Hora
        self.time_label = QLabel()
        self.statusBar().addPermanentWidget(self.time_label)
        self._update_time()
        
        # Timer para actualizar hora
        timer = QTimer(self)
        timer.timeout.connect(self._update_time)
        timer.start(1000)
        
    def _update_time(self):
        """Actualizar hora en barra de estado"""
        current_time = datetime.now().strftime("%H:%M:%S")
        self.time_label.setText(f"🕒 {current_time}")
        
    # === MÉTODOS DE FUNCIONALIDAD ===
    
    def _new_patient(self):
        """Nuevo paciente"""
        self._clear_form()
        QMessageBox.information(self, "Nuevo Paciente", "Formulario listo para nuevo paciente")
        
    def _edit_patient(self):
        """Editar paciente"""
        QMessageBox.information(self, "Editar", "Funcionalidad de edición - En desarrollo")
        
    def _delete_patient(self):
        """Eliminar paciente"""
        reply = QMessageBox.question(
            self, "Confirmar",
            "¿Está seguro de eliminar este paciente?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            QMessageBox.information(self, "Eliminado", "Paciente eliminado (demo)")
        
    def _save_patient(self):
        """Guardar paciente"""
        if not self.patient_name.text().strip():
            QMessageBox.warning(self, "Error", "El nombre es obligatorio")
            return
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO pacientes (nombre, cedula, fecha_nacimiento, telefono, email, direccion)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                self.patient_name.text(),
                self.patient_cedula.text(),
                self.patient_birthdate.date().toString("yyyy-MM-dd"),
                self.patient_phone.text(),
                self.patient_email.text(),
                self.patient_address.toPlainText()
            ))
            self.conn.commit()
            QMessageBox.information(self, "Éxito", "Paciente guardado correctamente")
            self._clear_form()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo guardar: {str(e)}")
        
    def _clear_form(self):
        """Limpiar formulario"""
        self.patient_name.clear()
        self.patient_cedula.clear()
        self.patient_birthdate.setDate(QDate(1990, 1, 1))
        self.patient_phone.clear()
        self.patient_email.clear()
        self.patient_address.clear()
        self.patient_allergies.clear()
        self.patient_medications.clear()
        
    def _show_appointments(self):
        """Mostrar citas"""
        QMessageBox.information(self, "Citas", "Módulo de citas - En desarrollo")
        
    def _show_reports(self):
        """Mostrar reportes"""
        QMessageBox.information(self, "Reportes", "Módulo de reportes - En desarrollo")
        
    def _show_about(self):
        """Mostrar información del sistema"""
        about_text = """
        <h3>Sistema de Historias Clínicas Dentales</h3>
        <p><b>Versión:</b> 1.0.0</p>
        <p><b>Desarrollado por:</b> Daniel333</p>
        <p>Sistema para gestión de clínica dental</p>
        <p>© 2024 - Todos los derechos reservados</p>
        """
        QMessageBox.about(self, "Acerca de", about_text)
        
    def closeEvent(self, event):
        """Manejar cierre de aplicación"""
        self.conn.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
