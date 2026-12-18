"""
Daniel Olivares Perez - TISolucions

Sistema de Historias Clínicas Dentales - Punto de entrada principal
Versión Tkinter
"""
import json
from logging import config
import sys
import os
import csv
import logging
import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, font
import sqlite3
import shutil
import datetime
import glob
from tkinter import filedialog
import platform
import subprocess

from reportlab.lib.styles import PropertySet

# Importar librerías para PDF
from reportlab.lib.pagesizes import letter, A4
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors

# Importar librerías para Excel
import openpyxl
from openpyxl.styles import Font, Alignment

# Para manejar imágenes (si usas firma escaneada)
from PIL import Image

# Configurar logging
def setup_logging():
    """Configura el sistema de logging"""
    Path('logs').mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/dental_system.log', encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

logger = setup_logging()

def install_dependencies():
    """Instala las dependencias del archivo requirements.txt"""
    print("Instalando dependencias...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("Dependencias instaladas correctamente")
        return True
    except subprocess.CalledProcessError:
        print("Error instalando dependencias")
        return False

def check_dependencies():
    """Verificar dependencias necesarias"""
    dependencies = []
    missing = []
    
    for dep in dependencies:
        try:
            __import__(dep.replace('-', '_'))
        except ImportError:
            missing.append(dep)
    
    if missing:
        logger.error(f"Dependencias faltantes: {missing}")
        
        if len(sys.argv) > 1 and sys.argv[1] == "--auto-install":
            if install_dependencies():
                return True
        
        print(f"\n❌ Dependencias faltantes: {', '.join(missing)}")
        print("Instala las dependencias con:")
        print("pip install -r requirements.txt")
        print("\nO ejecuta: python main.py --auto-install")
        return False
    
    logger.info("Todas las dependencias están instaladas")
    return True

def verificar_dependencias():
    """Verificar y ofrecer instalar dependencias faltantes"""
    dependencias = ['reportlab', 'PIL', 'openpyxl']
    faltantes = []
    
    for dep in dependencias:
        try:
            if dep == 'PIL':
                __import__('PIL')
            else:
                __import__(dep)
        except ImportError:
            faltantes.append(dep)
    
    if faltantes:
        print(f"⚠️ Dependencias faltantes: {', '.join(faltantes)}")
        
        respuesta = input("¿Deseas instalarlas automáticamente? (s/n): ")
        if respuesta.lower() == 's':
            print("Instalando dependencias...")
            import subprocess
            for dep in faltantes:
                if dep == 'PIL':
                    subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
                else:
                    subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print("✅ Dependencias instaladas")
            return True
        else:
            print("Instala manualmente con:")
            print("pip install reportlab Pillow openpyxl")
            return False
    
    return True

def setup_directories():
    """Crear directorios necesarios"""
    directories = [
        'logs', 
        'backups/database_backups', 
        'assets/exports', 
        'assets/images',
        'assets/archivos_pacientes',  # NUEVO: para fotos/radiografías
        'assets/archivos_pacientes/fotos',
        'assets/archivos_pacientes/radiografias',
        'assets/archivos_pacientes/documentos'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        logger.info(f"Directorio creado/verificado: {directory}")
    
    return True

def actualizar_tabla_citas(conn, cursor):
    """Agregar columnas faltantes a la tabla citas si es necesario"""
    try:
        # Verificar si la tabla citas existe
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='citas'")
        if not cursor.fetchone():
            return True  # La tabla no existe aún, se creará cuando sea necesario
            
        # Verificar qué columnas existen
        cursor.execute("PRAGMA table_info(citas)")
        columnas = [col[1] for col in cursor.fetchall()]
        
        # Columnas que deberían existir según main.py
        columnas_requeridas = [
            'tipo_cita', 'duracion', 'dentista', 'procedimiento', 'notas'
        ]
        
        columnas_a_agregar = []
        if 'tipo_cita' not in columnas:
            columnas_a_agregar.append("ADD COLUMN tipo_cita TEXT DEFAULT 'Consulta'")
        if 'duracion' not in columnas:
            columnas_a_agregar.append("ADD COLUMN duracion INTEGER DEFAULT 30")
        if 'dentista' not in columnas:
            columnas_a_agregar.append("ADD COLUMN dentista TEXT")
        if 'procedimiento' not in columnas:
            columnas_a_agregar.append("ADD COLUMN procedimiento TEXT")
        if 'notas' not in columnas:
            columnas_a_agregar.append("ADD COLUMN notas TEXT")  # ¡FALTABA ESTA!
        
        for columna in columnas_a_agregar:
            try:
                cursor.execute(f"ALTER TABLE citas {columna}")
                logger.info(f"Columna agregada: {columna}")
            except Exception as e:
                logger.warning(f"No se pudo agregar columna {columna}: {e}")
        
        conn.commit()
        logger.info(f"Tabla citas actualizada. Columnas agregadas: {len(columnas_a_agregar)}")
        return True
    except Exception as e:
        logger.error(f"Error actualizando tabla citas: {e}")
        return False

def setup_database():
    """Configura y verifica la base de datos"""
    logger.info("Configurando base de datos...")
    try:
        db_file = "dental_system.db"
        db_exists = os.path.exists(db_file)
        
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Verificar si la tabla pacientes existe
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='pacientes'")
        tabla_existe = cursor.fetchone() is not None
        
        if not tabla_existe:
            logger.info(f"Creando tabla 'pacientes'...")
            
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
            
            cursor.execute('''
                CREATE TABLE citas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paciente_id INTEGER,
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
            
            cursor.execute('''
                CREATE TABLE historial_clinico (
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
                    firma_doctor TEXT,           -- Firma doctor en base64
                    firma_paciente TEXT,         -- Firma paciente en base64
                    firma_doctor_ext TEXT,       -- Extensión del archivo (.jpg, .png, .pdf)
                    firma_paciente_ext TEXT,     -- Extensión del archivo
                    fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (paciente_id) REFERENCES pacientes(id)
                )
            ''')
            
            # NUEVA TABLA PARA ARCHIVOS/FOTOS
            cursor.execute('''
                CREATE TABLE archivos_pacientes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paciente_id INTEGER NOT NULL,
                    registro_id INTEGER, -- Opcional: puede vincularse a un registro clínico específico
                    tipo_archivo TEXT NOT NULL, -- 'foto', 'radiografia', 'documento', 'otro'
                    descripcion TEXT,
                    nombre_original TEXT NOT NULL,
                    nombre_archivo TEXT NOT NULL, -- Nombre en el sistema
                    ruta_archivo TEXT NOT NULL, -- Ruta relativa
                    fecha_subida TEXT DEFAULT CURRENT_TIMESTAMP,
                    fecha_captura TEXT, -- Fecha de la foto/radiografía
                    tamanio INTEGER, -- Tamaño en bytes
                    FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
                    FOREIGN KEY (registro_id) REFERENCES historial_clinico(id)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE historial_clinico (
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
                    firma_doctor TEXT,           -- NUEVO: firma del doctor (base64)
                    firma_paciente TEXT,         -- NUEVO: firma del paciente (base64)
                    firma_doctor_img BLOB,       -- NUEVO: imagen de firma del doctor (opcional)
                    firma_paciente_img BLOB,     -- NUEVO: imagen de firma del paciente (opcional)
                    fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP,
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
            logger.info("Tablas creadas con datos de ejemplo")
        else:
            logger.info("La tabla 'pacientes' ya existe")
            # Actualizar tabla citas si es necesario
            actualizar_tabla_citas(conn, cursor)
            
            # Verificar si la tabla historial_clinico existe y crearla si no
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='historial_clinico'")
            if not cursor.fetchone():
                logger.info("Creando tabla 'historial_clinico'...")
                cursor.execute('''
                    CREATE TABLE historial_clinico (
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
                logger.info("Tabla 'historial_clinico' creada")
            
            # Verificar si la tabla archivos_pacientes existe y crearla si no
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='archivos_pacientes'")
            if not cursor.fetchone():
                logger.info("Creando tabla 'archivos_pacientes'...")
                cursor.execute('''
                    CREATE TABLE archivos_pacientes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        paciente_id INTEGER NOT NULL,
                        registro_id INTEGER,
                        tipo_archivo TEXT NOT NULL,
                        descripcion TEXT,
                        nombre_original TEXT NOT NULL,
                        nombre_archivo TEXT NOT NULL,
                        ruta_archivo TEXT NOT NULL,
                        fecha_subida TEXT DEFAULT CURRENT_TIMESTAMP,
                        fecha_captura TEXT,
                        tamanio INTEGER,
                        FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
                        FOREIGN KEY (registro_id) REFERENCES historial_clinico(id)
                    )
                ''')
                conn.commit()
                logger.info("Tabla 'archivos_pacientes' creada")
        
        conn.close()
        logger.info(f"Base de datos SQLite configurada: {db_file}")
        return True
        
    except Exception as e:
        logger.error(f"Error configurando base de datos: {e}")
        return False

class SplashScreen:
    """Pantalla de inicio simple"""
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Sistema Dental")
        self.root.overrideredirect(True)
        
        width = 400
        height = 200
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.configure(bg="white")
        
        title_font = font.Font(family="Arial", size=20, weight="bold")
        title_label = tk.Label(
            self.root,
            text="Sistema Dental",
            font=title_font,
            bg="white",
            fg="#0066cc"
        )
        title_label.pack(pady=30)
        
        self.status_label = tk.Label(
            self.root,
            text="Iniciando aplicación...",
            font=("Arial", 12),
            bg="white",
            fg="#333333"
        )
        self.status_label.pack(pady=20)
        
        self.root.update()
    
    def update_status(self, message):
        self.status_label.config(text=message)
        self.root.update()
    
    def close(self):
        try:
            self.root.destroy()
        except:
            pass

class FirmaEscaneadaWindow:
    """Ventana para adjuntar firma escaneada"""
    
    def __init__(self, parent, titulo="Firma Escaneada", tipo="doctor"):
        self.parent = parent
        self.titulo = titulo
        self.tipo = tipo
        self.firma_path = None
        self.firma_base64 = None
        
        self.window = tk.Toplevel(parent)
        self.window.title(f"{titulo} - {tipo.capitalize()}")
        self.window.geometry("600x500")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_interface()
    
    def create_interface(self):
        """Crear interfaz para adjuntar firma escaneada"""
        main_frame = ttk.Frame(self.window, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        ttk.Label(main_frame, text=f"Firma Escaneada del {self.tipo.capitalize()}", 
                 font=("Arial", 14, "bold")).pack(pady=5)
        
        # Frame para previsualización
        preview_frame = ttk.LabelFrame(main_frame, text="Vista Previa", padding=10)
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Canvas para mostrar la imagen
        self.canvas = tk.Canvas(preview_frame, bg='white', height=200)
        self.canvas.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.image_label = ttk.Label(preview_frame, text="No hay imagen cargada")
        self.image_label.pack()
        
        # Información del archivo
        self.file_info = ttk.Label(preview_frame, text="", font=("Arial", 9))
        self.file_info.pack()
        
        # Botones
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="📁 Escanear/Elegir Archivo", 
                  command=self.seleccionar_archivo).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📸 Usar Cámara Web", 
                  command=self.usar_camara).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="✅ Guardar", 
                  command=self.guardar_firma).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="❌ Cancelar", 
                  command=self.window.destroy).pack(side=tk.LEFT, padx=5)
        
        # Formatos soportados
        ttk.Label(main_frame, text="Formatos soportados: JPG, PNG, PDF, TIFF", 
                 font=("Arial", 9), foreground="#666666").pack(pady=5)
    
    def seleccionar_archivo(self):
        """Seleccionar archivo de firma escaneada"""
        from tkinter import filedialog
        
        filetypes = [
            ("Imágenes", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif"),
            ("PDF", "*.pdf"),
            ("Todos los archivos", "*.*")
        ]
        
        file_path = filedialog.askopenfilename(
            title=f"Seleccionar firma escaneada del {self.tipo}",
            filetypes=filetypes
        )
        
        if file_path:
            self.procesar_archivo(file_path)
    
    def procesar_archivo(self, file_path):
        """Procesar el archivo seleccionado"""
        try:
            self.firma_path = file_path
            
            # Obtener información del archivo
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            
            # Convertir tamaño a formato legible
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024*1024:
                size_str = f"{file_size/1024:.1f} KB"
            else:
                size_str = f"{file_size/(1024*1024):.1f} MB"
            
            # Actualizar interfaz
            self.file_info.config(text=f"Archivo: {file_name} ({size_str})")
            
            # Mostrar previsualización si es imagen
            if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif')):
                try:
                    from PIL import Image, ImageTk
                    
                    # Cargar y redimensionar imagen
                    img = Image.open(file_path)
                    img.thumbnail((400, 200), Image.Resampling.LANCZOS)
                    
                    # Convertir para tkinter
                    img_tk = ImageTk.PhotoImage(img)
                    
                    # Mostrar en canvas
                    self.canvas.delete("all")
                    self.canvas.create_image(200, 100, image=img_tk, anchor=tk.CENTER)
                    self.canvas.image = img_tk  # Mantener referencia
                    
                    self.image_label.config(text="")
                    
                except ImportError:
                    self.image_label.config(text="Imagen cargada (instale Pillow para vista previa)")
            elif file_path.lower().endswith('.pdf'):
                self.image_label.config(text="📄 Documento PDF cargado")
                self.canvas.delete("all")
                self.canvas.create_text(200, 100, text="📄 PDF", 
                                       font=("Arial", 24), fill="#666666")
            else:
                self.image_label.config(text="Archivo cargado")
                
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo procesar el archivo:\n{str(e)}")
    
    def usar_camara(self):
        """Usar cámara web para capturar firma"""
        try:
            import cv2
            from PIL import Image, ImageTk
            
            # Crear ventana para cámara
            cam_window = tk.Toplevel(self.window)
            cam_window.title("Capturar con Cámara")
            cam_window.geometry("640x520")
            
            # Frame para video
            video_frame = ttk.Frame(cam_window)
            video_frame.pack(pady=10)
            
            # Label para mostrar video
            video_label = ttk.Label(video_frame)
            video_label.pack()
            
            # Botones
            btn_frame = ttk.Frame(cam_window)
            btn_frame.pack(pady=10)
            
            capturar_btn = ttk.Button(btn_frame, text="📸 Capturar")
            capturar_btn.pack(side=tk.LEFT, padx=5)
            
            cancelar_btn = ttk.Button(btn_frame, text="Cancelar", 
                                     command=cam_window.destroy)
            cancelar_btn.pack(side=tk.LEFT, padx=5)
            
            # Inicializar cámara
            cap = cv2.VideoCapture(0)
            
            def update_frame():
                ret, frame = cap.read()
                if ret:
                    # Convertir de BGR a RGB
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    # Convertir a Image de PIL
                    img = Image.fromarray(rgb)
                    img.thumbnail((600, 400))
                    
                    # Convertir para tkinter
                    img_tk = ImageTk.PhotoImage(image=img)
                    
                    # Actualizar label
                    video_label.config(image=img_tk)
                    video_label.image = img_tk
                    
                    # Programar siguiente actualización
                    cam_window.after(10, update_frame)
            
            def capturar_imagen():
                ret, frame = cap.read()
                if ret:
                    # Guardar imagen temporal
                    temp_path = f"firma_camara_{self.tipo}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                    cv2.imwrite(temp_path, frame)
                    
                    # Procesar archivo
                    self.procesar_archivo(temp_path)
                    
                    # Liberar cámara y cerrar ventana
                    cap.release()
                    cam_window.destroy()
                    
                    messagebox.showinfo("Capturado", "Imagen capturada correctamente")
            
            # Asignar función al botón
            capturar_btn.config(command=capturar_imagen)
            
            # Iniciar actualización de frames
            update_frame()
            
            # Liberar cámara al cerrar
            def on_closing():
                cap.release()
                cam_window.destroy()
            
            cam_window.protocol("WM_DELETE_WINDOW", on_closing)
            
        except ImportError:
            messagebox.showerror(
                "Cámara no disponible", 
                "Instale OpenCV y Pillow para usar la cámara:\n\n"
                "pip install opencv-python Pillow"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo acceder a la cámara:\n{str(e)}")
    
    def guardar_firma(self):
        """Guardar la firma escaneada"""
        if not self.firma_path:
            messagebox.showwarning("Sin archivo", "Seleccione un archivo primero")
            return
        
        try:
            # Convertir a base64
            import base64
            
            with open(self.firma_path, 'rb') as f:
                file_data = f.read()
                self.firma_base64 = base64.b64encode(file_data).decode('utf-8')
            
            # También guardar la extensión del archivo
            file_ext = os.path.splitext(self.firma_path)[1].lower()
            self.file_extension = file_ext
            
            messagebox.showinfo("Firma Guardada", 
                              f"Firma del {self.tipo} guardada correctamente\n"
                              f"Tipo: {file_ext if file_ext else 'Desconocido'}")
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la firma:\n{str(e)}")

class MainWindow:
    """Ventana principal de la aplicación"""
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Sistema de Historias Clínicas Dentales")
        self.root.geometry("1200x700")
    
        if os.path.exists("assets/icon.ico"):
            self.root.iconbitmap("assets/icon.ico")
    
        style = ttk.Style()
        style.theme_use("clam")
    
        default_font = font.Font(family="Arial", size=10)
        self.root.option_add("*Font", default_font)
    
        self.conn = sqlite3.connect("dental_system.db")
    
        # Inicializar variables de historial
        self.historial_info_var = None  # Se creará en create_historial_tab
    
        self.create_interface()
    
        # Actualizar tabla historial si es necesario
        self.actualizar_tabla_historial()
    
    def create_interface(self):
        """Crear la interfaz de usuario"""
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        title_font = font.Font(family="Arial", size=24, weight="bold")
        title_label = tk.Label(
            main_frame,
            text="SISTEMA DE HISTORIAS CLÍNICAS DENTALES",
            font=title_font,
            fg="#0066cc"
        )
        title_label.pack(pady=(0, 20))
        
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # Pestaña 1: Pacientes
        tab_pacientes = ttk.Frame(notebook)
        self.create_pacientes_tab(tab_pacientes)
        notebook.add(tab_pacientes, text="Pacientes")
        
        # Pestaña 2: Citas
        tab_citas = ttk.Frame(notebook)
        self.create_citas_tab(tab_citas)
        notebook.add(tab_citas, text="Citas")
        
        # Pestaña 3: Historial
        tab_historial = ttk.Frame(notebook)
        self.create_historial_tab(tab_historial)
        notebook.add(tab_historial, text="Historial")
        
        # Pestaña 4: Configuración
        tab_config = ttk.Frame(notebook)
        self.create_config_tab(tab_config)
        notebook.add(tab_config, text="Configuración")
        
        # Barra de estado
        status_bar = ttk.Frame(self.root, relief=tk.SUNKEN)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        status_label = tk.Label(
            status_bar,
            text="Sistema Dental v1.0.0 - © 2026 TISolucions",
            anchor=tk.W
        )
        status_label.pack(side=tk.LEFT, padx=5)
        
        # Botón de salir
        btn_salir = ttk.Button(
            main_frame,
            text="Salir",
            command=self.on_closing
        )
        btn_salir.pack(pady=10)
    
    # ========== MÉTODOS DE PACIENTES ==========
    
    def create_pacientes_tab(self, parent):
        """Crear pestaña de pacientes"""
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(btn_frame, text="Nuevo Paciente", command=self.nuevo_paciente).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Editar Paciente", command=self.editar_paciente).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Eliminar Paciente", command=self.eliminar_paciente).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Actualizar", command=self.actualizar_lista_pacientes).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Archivos", command=self.abrir_archivos_paciente_desde_lista).pack(side=tk.LEFT, padx=5)
        
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        ttk.Button(search_frame, text="🔍 Buscar", command=self.buscar_pacientes).pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Limpiar", command=self.limpiar_busqueda).pack(side=tk.LEFT)
        
        columns = ("ID", "Nombre", "Apellido", "Cédula", "Teléfono", "Email")
        self.tree_pacientes = ttk.Treeview(parent, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.tree_pacientes.heading(col, text=col)
            self.tree_pacientes.column(col, width=100)
        
        self.tree_pacientes.column("ID", width=50)
        self.tree_pacientes.column("Nombre", width=150)
        self.tree_pacientes.column("Apellido", width=150)
        self.tree_pacientes.column("Cédula", width=100)
        self.tree_pacientes.column("Teléfono", width=100)
        self.tree_pacientes.column("Email", width=200)
        
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.tree_pacientes.yview)
        self.tree_pacientes.configure(yscrollcommand=scrollbar.set)
        
        self.tree_pacientes.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)
        
        self.tree_pacientes.bind("<Double-1>", self.editar_paciente)
        self.actualizar_lista_pacientes()
    
    def actualizar_lista_pacientes(self, buscar_texto=""):
        """Actualizar la lista de pacientes desde la base de datos"""
        for item in self.tree_pacientes.get_children():
            self.tree_pacientes.delete(item)
        
        cursor = self.conn.cursor()
        
        if buscar_texto:
            query = """
            SELECT id, nombre, apellido, cedula, telefono, email 
            FROM pacientes 
            WHERE nombre LIKE ? OR apellido LIKE ? OR cedula LIKE ? OR email LIKE ?
            ORDER BY apellido, nombre
            """
            search_term = f"%{buscar_texto}%"
            cursor.execute(query, (search_term, search_term, search_term, search_term))
        else:
            query = """
            SELECT id, nombre, apellido, cedula, telefono, email 
            FROM pacientes 
            ORDER BY apellido, nombre
            """
            cursor.execute(query)
        
        pacientes = cursor.fetchall()
        for paciente in pacientes:
            self.tree_pacientes.insert("", tk.END, values=paciente)
        
        print(f"✅ {len(pacientes)} pacientes cargados")
    
    def nuevo_paciente(self):
        """Mostrar formulario para nuevo paciente"""
        self.mostrar_formulario_paciente()
    
    def editar_paciente(self, event=None):
        """Editar paciente seleccionado"""
        selection = self.tree_pacientes.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un paciente para editar")
            return
        
        item = self.tree_pacientes.item(selection[0])
        paciente_id = item['values'][0]
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM pacientes WHERE id = ?", (paciente_id,))
        paciente = cursor.fetchone()
        
        if paciente:
            self.mostrar_formulario_paciente(paciente)
        else:
            messagebox.showerror("Error", "No se encontró el paciente")
    
    def eliminar_paciente(self):
        """Eliminar paciente seleccionado"""
        selection = self.tree_pacientes.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un paciente para eliminar")
            return
        
        item = self.tree_pacientes.item(selection[0])
        paciente_id = item['values'][0]
        nombre = f"{item['values'][1]} {item['values'][2]}"
        
        if messagebox.askyesno("Confirmar", f"¿Eliminar paciente:\n{nombre}?"):
            try:
                cursor = self.conn.cursor()
                cursor.execute("DELETE FROM pacientes WHERE id = ?", (paciente_id,))
                self.conn.commit()
                self.actualizar_lista_pacientes()
                messagebox.showinfo("Eliminado", "Paciente eliminado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar:\n{str(e)}")
    
    def buscar_pacientes(self):
        """Buscar pacientes según texto ingresado"""
        buscar_texto = self.search_var.get().strip()
        self.actualizar_lista_pacientes(buscar_texto)
    
    def limpiar_busqueda(self):
        """Limpiar búsqueda y mostrar todos los pacientes"""
        self.search_var.set("")
        self.actualizar_lista_pacientes()
    
    def mostrar_formulario_paciente(self, paciente=None):
        """Mostrar formulario para crear/editar paciente"""
        formulario = tk.Toplevel(self.root)
        formulario.title("Nuevo Paciente" if not paciente else "Editar Paciente")
        formulario.geometry("500x600")
        formulario.transient(self.root)
        formulario.grab_set()
        
        var_nombre = tk.StringVar(value=paciente[1] if paciente else "")
        var_apellido = tk.StringVar(value=paciente[2] if paciente else "")
        var_cedula = tk.StringVar(value=paciente[3] if paciente else "")
        var_fecha_nac = tk.StringVar(value=paciente[4] if paciente else "")
        var_telefono = tk.StringVar(value=paciente[5] if paciente else "")
        var_email = tk.StringVar(value=paciente[6] if paciente else "")
        var_direccion = tk.StringVar(value=paciente[7] if paciente else "")
        var_notas = tk.StringVar(value=paciente[9] if paciente else "")
        
        main_frame = ttk.Frame(formulario, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Datos del Paciente", 
                  font=("Arial", 16, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        campos = [
            ("Nombre:", var_nombre, 1),
            ("Apellido:", var_apellido, 2),
            ("Cédula:", var_cedula, 3),
            ("Fecha Nacimiento (YYYY-MM-DD):", var_fecha_nac, 4),
            ("Teléfono:", var_telefono, 5),
            ("Email:", var_email, 6),
            ("Dirección:", var_direccion, 7),
        ]
        
        for i, (label_text, variable, row) in enumerate(campos):
            ttk.Label(main_frame, text=label_text).grid(row=row, column=0, sticky=tk.W, pady=5)
            ttk.Entry(main_frame, textvariable=variable, width=40).grid(row=row, column=1, pady=5, padx=(10, 0))
        
        ttk.Label(main_frame, text="Notas:").grid(row=8, column=0, sticky=tk.NW, pady=5)
        text_notas = tk.Text(main_frame, width=40, height=8)
        text_notas.grid(row=8, column=1, pady=5, padx=(10, 0))
        if paciente:
            text_notas.insert("1.0", var_notas.get())
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=9, column=0, columnspan=2, pady=20)
        
        def guardar_paciente():
            try:
                cursor = self.conn.cursor()
                
                datos = (
                    var_nombre.get().strip(),
                    var_apellido.get().strip(),
                    var_cedula.get().strip(),
                    var_fecha_nac.get().strip(),
                    var_telefono.get().strip(),
                    var_email.get().strip(),
                    var_direccion.get().strip(),
                    text_notas.get("1.0", tk.END).strip()
                )
                
                if paciente:
                    cursor.execute("""
                        UPDATE pacientes 
                        SET nombre=?, apellido=?, cedula=?, fecha_nacimiento=?, 
                            telefono=?, email=?, direccion=?, notas=?
                        WHERE id=?
                    """, datos + (paciente[0],))
                    mensaje = "Paciente actualizado correctamente"
                else:
                    cursor.execute("""
                        INSERT INTO pacientes 
                        (nombre, apellido, cedula, fecha_nacimiento, telefono, email, direccion, notas)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, datos)
                    mensaje = "Paciente creado correctamente"
                
                self.conn.commit()
                self.actualizar_lista_pacientes()
                formulario.destroy()
                messagebox.showinfo("Guardado", mensaje)
                
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Ya existe un paciente con esa cédula")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar:\n{str(e)}")
        
        ttk.Button(btn_frame, text="Guardar", command=guardar_paciente).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=formulario.destroy).pack(side=tk.LEFT, padx=5)
    
    def abrir_archivos_paciente_desde_lista(self):
        """Abrir ventana de archivos desde la lista de pacientes"""
        selection = self.tree_pacientes.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un paciente primero")
            return
    
        item = self.tree_pacientes.item(selection[0])
        paciente_id = item['values'][0]
        nombre_paciente = f"{item['values'][1]} {item['values'][2]}"
    
        # Abrir ventana de archivos
        ArchivosWindow(self.root, paciente_id, nombre_paciente, self.conn)
    
    # ========== MÉTODOS DE CITAS ==========
    
    def create_citas_tab(self, parent):
        """Crear pestaña completa de gestión de citas"""
    
        # Frame principal con paneles
        main_frame = ttk.Frame(parent)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
        # Panel izquierdo (formulario)
        left_frame = ttk.LabelFrame(main_frame, text="Nueva/Editar Cita", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
    
        # Panel derecho (lista de citas)
        right_frame = ttk.LabelFrame(main_frame, text="Citas Programadas", padding=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
    
        # ========== FORMULARIO DE CITA ==========
        self.form_cita_vars = {
            'id': tk.StringVar(),
            'paciente_id': tk.StringVar(),
            'paciente_nombre': tk.StringVar(),
            'fecha': tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d")),
            'hora': tk.StringVar(value="09:00"),
            'tipo_cita': tk.StringVar(value="Consulta"),
            'duracion': tk.IntVar(value=30),
            'estado': tk.StringVar(value="programada"),
            'dentista': tk.StringVar(value="Dr. Principal"),
            'procedimiento': tk.StringVar(),
            'notas': tk.StringVar()
        }
    
        # Fila 0: Paciente
        ttk.Label(left_frame, text="Paciente:").grid(row=0, column=0, sticky=tk.W, pady=5)
    
        paciente_frame = ttk.Frame(left_frame)
        paciente_frame.grid(row=0, column=1, sticky=tk.EW, pady=5)
    
        ttk.Entry(paciente_frame, textvariable=self.form_cita_vars['paciente_nombre'], 
                state='readonly', width=25).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(paciente_frame, text="Seleccionar", 
                command=self.seleccionar_paciente_cita).pack(side=tk.LEFT)
    
        # Fila 1: Fecha y Hora
        ttk.Label(left_frame, text="Fecha:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(left_frame, textvariable=self.form_cita_vars['fecha'], width=15).grid(row=1, column=1, sticky=tk.W, pady=5)
    
        ttk.Label(left_frame, text="Hora:").grid(row=1, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        ttk.Entry(left_frame, textvariable=self.form_cita_vars['hora'], width=10).grid(row=1, column=3, sticky=tk.W, pady=5)
    
        # Fila 2: Tipo y Duración
        ttk.Label(left_frame, text="Tipo:").grid(row=2, column=0, sticky=tk.W, pady=5)
        tipo_combo = ttk.Combobox(left_frame, textvariable=self.form_cita_vars['tipo_cita'], 
                                values=["Consulta", "Limpieza", "Extracción", "Ortodoncia", 
                                        "Blanqueamiento", "Otro"], width=15)
        tipo_combo.grid(row=2, column=1, sticky=tk.W, pady=5)
    
        ttk.Label(left_frame, text="Duración (min):").grid(row=2, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        ttk.Spinbox(left_frame, textvariable=self.form_cita_vars['duracion'], 
                    from_=15, to=240, increment=15, width=8).grid(row=2, column=3, sticky=tk.W, pady=5)
    
        # Fila 3: Dentista y Estado
        ttk.Label(left_frame, text="Dentista:").grid(row=3, column=0, sticky=tk.W, pady=5)
        dentista_combo = ttk.Combobox(left_frame, textvariable=self.form_cita_vars['dentista'], 
                                    values=["Dr. Principal", "Dra. Asistente", "Dr. Especialista"], width=15)
        dentista_combo.grid(row=3, column=1, sticky=tk.W, pady=5)
    
        ttk.Label(left_frame, text="Estado:").grid(row=3, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        estado_combo = ttk.Combobox(left_frame, textvariable=self.form_cita_vars['estado'], 
                                values=["programada", "confirmada", "completada", "cancelada"], width=12)
        estado_combo.grid(row=3, column=3, sticky=tk.W, pady=5)
    
        # Fila 4: Procedimiento
        ttk.Label(left_frame, text="Procedimiento:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Entry(left_frame, textvariable=self.form_cita_vars['procedimiento'], 
                width=40).grid(row=4, column=1, columnspan=3, sticky=tk.EW, pady=5)
    
        # Fila 5: Notas
        ttk.Label(left_frame, text="Notas:").grid(row=5, column=0, sticky=tk.NW, pady=5)
        self.cita_notas_text = tk.Text(left_frame, width=40, height=8)
        self.cita_notas_text.grid(row=5, column=1, columnspan=3, sticky=tk.EW, pady=5)
    
        # Botones del formulario
        btn_frame = ttk.Frame(left_frame)
        btn_frame.grid(row=6, column=0, columnspan=4, pady=15)
    
        ttk.Button(btn_frame, text="Nueva Cita", command=self.nueva_cita).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Guardar", command=self.guardar_cita).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=self.cancelar_form_cita).pack(side=tk.LEFT, padx=5)
    
        # ========== LISTA DE CITAS ==========
    
        # Frame de filtros
        filter_frame = ttk.Frame(right_frame)
        filter_frame.pack(fill=tk.X, pady=(0, 10))
    
        ttk.Label(filter_frame, text="Filtrar por fecha:").pack(side=tk.LEFT, padx=(0, 5))
    
        self.filtro_fecha = tk.StringVar(value="hoy")
        fecha_combo = ttk.Combobox(filter_frame, textvariable=self.filtro_fecha, 
                               values=["hoy", "mañana", "esta semana", "este mes", "todas"], 
                               width=12, state="readonly")
        fecha_combo.pack(side=tk.LEFT, padx=(0, 10))
        fecha_combo.bind("<<ComboboxSelected>>", lambda e: self.cargar_citas())
    
        ttk.Button(filter_frame, text="Actualizar", command=self.cargar_citas).pack(side=tk.LEFT, padx=5)
    
        # Treeview de citas
        columns = ("ID", "Paciente", "Fecha", "Hora", "Tipo", "Dentista", "Estado")
        self.tree_citas = ttk.Treeview(right_frame, columns=columns, show="headings", height=20)
    
        # Configurar columnas
        col_widths = [50, 150, 100, 80, 100, 120, 100]
        for col, width in zip(columns, col_widths):
            self.tree_citas.heading(col, text=col)
            self.tree_citas.column(col, width=width)
    
        # Scrollbar
        scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.tree_citas.yview)
        self.tree_citas.configure(yscrollcommand=scrollbar.set)
    
        self.tree_citas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
        # Frame de botones para la lista
        list_btn_frame = ttk.Frame(right_frame)
        list_btn_frame.pack(fill=tk.X, pady=(10, 0))
    
        ttk.Button(list_btn_frame, text="Editar", command=self.editar_cita).pack(side=tk.LEFT, padx=2)
        ttk.Button(list_btn_frame, text="Eliminar", command=self.eliminar_cita).pack(side=tk.LEFT, padx=2)
        ttk.Button(list_btn_frame, text="Confirmar", command=self.confirmar_cita).pack(side=tk.LEFT, padx=2)
        ttk.Button(list_btn_frame, text="Completar", command=self.completar_cita).pack(side=tk.LEFT, padx=2)
    
        # Cargar citas iniciales
        self.cargar_citas()
    
        # Vincular doble clic
        self.tree_citas.bind("<Double-1>", lambda e: self.editar_cita())
        
    def abrir_archivos_paciente(self):
        """Abrir ventana de gestión de archivos del paciente"""
        selection = self.tree_pacientes_historial.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un paciente primero")
            return
    
        item = self.tree_pacientes_historial.item(selection[0])
        paciente_id = item['values'][0]
        nombre_paciente = f"{item['values'][1]} {item['values'][2]}"
    
        # Abrir ventana de archivos
        ArchivosWindow(self.root, paciente_id, nombre_paciente, self.conn)
    
    def seleccionar_paciente_cita(self):
        """Ventana para seleccionar paciente para cita"""
        selec_window = tk.Toplevel(self.root)
        selec_window.title("Seleccionar Paciente")
        selec_window.geometry("600x400")
        selec_window.transient(self.root)
        selec_window.grab_set()
    
        # Treeview de pacientes
        columns = ("ID", "Nombre", "Apellido", "Cédula", "Teléfono")
        tree = ttk.Treeview(selec_window, columns=columns, show="headings", height=15)
    
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100)
    
        tree.column("ID", width=50)
        tree.column("Nombre", width=120)
        tree.column("Apellido", width=120)
    
        scrollbar = ttk.Scrollbar(selec_window, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
    
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)
    
        # Cargar pacientes
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, nombre, apellido, cedula, telefono FROM pacientes ORDER BY apellido, nombre")
    
        for paciente in cursor.fetchall():
            tree.insert("", tk.END, values=paciente)
    
        def seleccionar():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Seleccionar", "Seleccione un paciente")
                return
        
            item = tree.item(selection[0])
            paciente_id = item['values'][0]
            nombre_completo = f"{item['values'][1]} {item['values'][2]}"
        
            self.form_cita_vars['paciente_id'].set(paciente_id)
            self.form_cita_vars['paciente_nombre'].set(nombre_completo)
            selec_window.destroy()
    
        btn_frame = ttk.Frame(selec_window)
        btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
    
        ttk.Button(btn_frame, text="Seleccionar", command=seleccionar).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=selec_window.destroy).pack(side=tk.RIGHT)
    
    def nueva_cita(self):
        """Limpiar formulario para nueva cita"""
        for var in self.form_cita_vars.values():
            if isinstance(var, tk.StringVar):
                var.set("")
    
        self.form_cita_vars['id'].set("")
        self.form_cita_vars['paciente_id'].set("")
        self.form_cita_vars['paciente_nombre'].set("")
        self.form_cita_vars['fecha'].set(datetime.date.today().strftime("%Y-%m-%d"))
        self.form_cita_vars['hora'].set("09:00")
        self.form_cita_vars['tipo_cita'].set("Consulta")
        self.form_cita_vars['duracion'].set(30)
        self.form_cita_vars['estado'].set("programada")
        self.form_cita_vars['dentista'].set("Dr. Principal")
        self.form_cita_vars['procedimiento'].set("")
        self.cita_notas_text.delete("1.0", tk.END)
    
    def cargar_citas(self):
        """Cargar citas según filtro seleccionado"""
        # Limpiar treeview
        for item in self.tree_citas.get_children():
            self.tree_citas.delete(item)
    
        cursor = self.conn.cursor()
    
        # Construir query según filtro
        filtro = self.filtro_fecha.get()
        query = """
            SELECT c.id, p.nombre || ' ' || p.apellido, c.fecha, c.hora, 
                c.tipo_cita, c.dentista, c.estado
            FROM citas c
            LEFT JOIN pacientes p ON c.paciente_id = p.id
            WHERE 1=1
        """
        params = []
    
        hoy = datetime.date.today()
    
        if filtro == "hoy":
            query += " AND c.fecha = ?"
            params.append(hoy.strftime("%Y-%m-%d"))
        elif filtro == "mañana":
            query += " AND c.fecha = ?"
            params.append((hoy + datetime.timedelta(days=1)).strftime("%Y-%m-%d"))
        elif filtro == "esta semana":
            start_week = hoy - datetime.timedelta(days=hoy.weekday())
            end_week = start_week + datetime.timedelta(days=6)
            query += " AND c.fecha BETWEEN ? AND ?"
            params.extend([start_week.strftime("%Y-%m-%d"), end_week.strftime("%Y-%m-%d")])
        elif filtro == "este mes":
            start_month = hoy.replace(day=1)
            if hoy.month == 12:
                end_month = hoy.replace(year=hoy.year + 1, month=1, day=1) - datetime.timedelta(days=1)
            else:
                end_month = hoy.replace(month=hoy.month + 1, day=1) - datetime.timedelta(days=1)
            query += " AND c.fecha BETWEEN ? AND ?"
            params.extend([start_month.strftime("%Y-%m-%d"), end_month.strftime("%Y-%m-%d")])
    
        query += " ORDER BY c.fecha, c.hora"
    
        cursor.execute(query, params)
        citas = cursor.fetchall()
    
        for cita in citas:
            self.tree_citas.insert("", tk.END, values=cita)
    
    def guardar_cita(self):
        """Guardar o actualizar una cita"""
        try:
            cursor = self.conn.cursor()
        
            datos = (
                self.form_cita_vars['paciente_id'].get(),
                self.form_cita_vars['fecha'].get(),
                self.form_cita_vars['hora'].get(),
                self.form_cita_vars['tipo_cita'].get(),
                self.form_cita_vars['duracion'].get(),
                self.form_cita_vars['estado'].get(),
                self.form_cita_vars['dentista'].get(),
                self.form_cita_vars['procedimiento'].get(),
                self.cita_notas_text.get("1.0", tk.END).strip()
            )
        
            cita_id = self.form_cita_vars['id'].get()
        
            if cita_id:  # Editar
                cursor.execute("""
                    UPDATE citas 
                    SET paciente_id=?, fecha=?, hora=?, tipo_cita=?, duracion=?,
                        estado=?, dentista=?, procedimiento=?, notas=?
                    WHERE id=?
                """, datos + (cita_id,))
                mensaje = "Cita actualizada correctamente"
            else:  # Nuevo
                cursor.execute("""
                    INSERT INTO citas 
                    (paciente_id, fecha, hora, tipo_cita, duracion, estado, 
                     dentista, procedimiento, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, datos)
                mensaje = "Cita creada correctamente"
        
            self.conn.commit()
            self.cargar_citas()
            self.nueva_cita()
            messagebox.showinfo("Guardado", mensaje)
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la cita:\n{str(e)}")
    
    def editar_cita(self):
        """Editar cita seleccionada"""
        selection = self.tree_citas.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione una cita para editar")
            return
    
        item = self.tree_citas.item(selection[0])
        cita_id = item['values'][0]
    
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT c.id, c.paciente_id, c.fecha, c.hora, c.tipo_cita, 
                   c.duracion, c.estado, c.dentista, c.procedimiento, c.notas,
                   p.nombre || ' ' || p.apellido as paciente_nombre
            FROM citas c
            LEFT JOIN pacientes p ON c.paciente_id = p.id
            WHERE c.id = ?
        """, (cita_id,))
    
        cita = cursor.fetchone()
    
        if cita:
            # Llenar formulario
            self.form_cita_vars['id'].set(cita[0])
            self.form_cita_vars['paciente_id'].set(cita[1])
            self.form_cita_vars['paciente_nombre'].set(cita[10])  # índice 10 - paciente_nombre
            self.form_cita_vars['fecha'].set(cita[2])
            self.form_cita_vars['hora'].set(cita[3])
            self.form_cita_vars['tipo_cita'].set(cita[4])
            self.form_cita_vars['duracion'].set(cita[5])
            self.form_cita_vars['estado'].set(cita[6])
            self.form_cita_vars['dentista'].set(cita[7])
            self.form_cita_vars['procedimiento'].set(cita[8] if cita[8] else "")
            self.cita_notas_text.delete("1.0", tk.END)
            if cita[9]:
                self.cita_notas_text.insert("1.0", cita[9])
    
    def eliminar_cita(self):
        """Eliminar cita seleccionada"""
        selection = self.tree_citas.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione una cita para eliminar")
            return
    
        item = self.tree_citas.item(selection[0])
        cita_id = item['values'][0]
        paciente = item['values'][1]
        fecha = item['values'][2]
        hora = item['values'][3]
    
        if messagebox.askyesno("Confirmar", f"¿Eliminar cita de {paciente}\npara el {fecha} a las {hora}?"):
            try:
                cursor = self.conn.cursor()
                cursor.execute("DELETE FROM citas WHERE id = ?", (cita_id,))
                self.conn.commit()
                self.cargar_citas()
                messagebox.showinfo("Eliminada", "Cita eliminada correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar:\n{str(e)}")
    
    def confirmar_cita(self):
        """Confirmar cita seleccionada"""
        selection = self.tree_citas.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione una cita para confirmar")
            return
    
        item = self.tree_citas.item(selection[0])
        cita_id = item['values'][0]
    
        try:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE citas SET estado='confirmada' WHERE id=?", (cita_id,))
            self.conn.commit()
            self.cargar_citas()
            messagebox.showinfo("Confirmada", "Cita confirmada correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo confirmar:\n{str(e)}")
    
    def completar_cita(self):
        """Marcar cita como completada"""
        selection = self.tree_citas.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione una cita para completar")
            return
    
        item = self.tree_citas.item(selection[0])
        cita_id = item['values'][0]
    
        try:
            cursor = self.conn.cursor()
            cursor.execute("UPDATE citas SET estado='completada' WHERE id=?", (cita_id,))
            self.conn.commit()
            self.cargar_citas()
            messagebox.showinfo("Completada", "Cita marcada como completada")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo completar:\n{str(e)}")
    
    def cancelar_form_cita(self):
        """Limpiar formulario de cita"""
        self.nueva_cita()
    
    # ========== MÉTODOS DE HISTORIAL ==========
    
    def create_historial_tab(self, parent):
        """Crear pestaña completa de historial clínico"""
        from datetime import datetime
    
        # Frame principal
        main_frame = ttk.Frame(parent)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
        # Panel izquierdo (lista de pacientes y controles)
        left_frame = ttk.LabelFrame(main_frame, text="Pacientes", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
    
        # Panel derecho (historial del paciente seleccionado)
        right_frame = ttk.LabelFrame(main_frame, text="Historial Clínico", padding=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
    
    # ========== PANEL IZQUIERDO: LISTA DE PACIENTES ==========
    
        # Frame de búsqueda
        search_frame = ttk.Frame(left_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
    
        ttk.Label(search_frame, text="Buscar:").pack(side=tk.LEFT, padx=(0, 5))
        self.historial_search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.historial_search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=(0, 5), fill=tk.X, expand=True)
    
        ttk.Button(search_frame, text="🔍", width=3, 
                command=lambda: self.cargar_pacientes_historial(self.historial_search_var.get())).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(search_frame, text="Limpiar", 
                command=lambda: [self.historial_search_var.set(""), self.cargar_pacientes_historial()]).pack(side=tk.LEFT)
    
        # Treeview de pacientes - ¡ESTE ES EL NOMBRE CORRECTO!
        columns_pac = ("ID", "Nombre", "Apellido", "Cédula")
        self.tree_pacientes_historial = ttk.Treeview(left_frame, columns=columns_pac, show="headings", height=15)
    
        for col in columns_pac:
            self.tree_pacientes_historial.heading(col, text=col)
    
        self.tree_pacientes_historial.column("ID", width=50)
        self.tree_pacientes_historial.column("Nombre", width=120)
        self.tree_pacientes_historial.column("Apellido", width=120)
        self.tree_pacientes_historial.column("Cédula", width=100)
    
        scrollbar_pac = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.tree_pacientes_historial.yview)
        self.tree_pacientes_historial.configure(yscrollcommand=scrollbar_pac.set)
    
        self.tree_pacientes_historial.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_pac.pack(side=tk.RIGHT, fill=tk.Y)
    
        # Botones de pacientes
        btn_frame_pac = ttk.Frame(left_frame)
        btn_frame_pac.pack(fill=tk.X, pady=(10, 0))
    
        ttk.Button(btn_frame_pac, text="Ver Historial", 
                    command=self.ver_historial_paciente).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_pac, text="Nuevo Registro", 
                    command=self.nuevo_registro_historial).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_pac, text="Actualizar", 
                    command=lambda: self.cargar_pacientes_historial()).pack(side=tk.LEFT, padx=2)
    
    # ========== PANEL DERECHO: HISTORIAL CLÍNICO ==========

        # Frame de información del paciente
        info_frame = ttk.LabelFrame(right_frame, text="Información del Paciente", padding=10)
        info_frame.pack(fill=tk.X, pady=(0, 10))

        # Variables para mostrar información del paciente
        self.historial_info_var = {
            'paciente_id': tk.StringVar(value=""),
            'nombre_completo': tk.StringVar(value=""),
            'cedula': tk.StringVar(value=""),
            'telefono': tk.StringVar(value=""),
            'edad': tk.StringVar(value="")
        }
    
        # Crear etiquetas de información
        info_grid = ttk.Frame(info_frame)
        info_grid.pack(fill=tk.X)

        # Fila 1: Nombre
        ttk.Label(info_grid, text="Paciente:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Label(info_grid, textvariable=self.historial_info_var['nombre_completo'], 
                font=('Arial', 10, 'bold')).grid(row=0, column=1, sticky=tk.W, pady=2, padx=(5, 20))

        # Fila 1: Cédula
        ttk.Label(info_grid, text="Cédula:").grid(row=0, column=2, sticky=tk.W, pady=2)
        ttk.Label(info_grid, textvariable=self.historial_info_var['cedula']).grid(row=0, column=3, sticky=tk.W, pady=2, padx=5)

        # Fila 2: Teléfono
        ttk.Label(info_grid, text="Teléfono:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Label(info_grid, textvariable=self.historial_info_var['telefono']).grid(row=1, column=1, sticky=tk.W, pady=2, padx=5)

        # Fila 2: Edad
        ttk.Label(info_grid, text="Edad:").grid(row=1, column=2, sticky=tk.W, pady=2)
        ttk.Label(info_grid, textvariable=self.historial_info_var['edad']).grid(row=1, column=3, sticky=tk.W, pady=2, padx=5)

        # Frame para Treeview con scroll horizontal y vertical
        tree_frame = ttk.Frame(right_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        # Treeview del historial - ¡ESTE ES EL NOMBRE CORRECTO!
        columns_his = ("ID", "Fecha", "Tipo Consulta", "Diagnóstico", "Tratamiento", "Dentista")
        self.tree_historial = ttk.Treeview(tree_frame, columns=columns_his, show="headings", height=12)
        self.tree_historial.insert("", tk.END, values=("", "← Seleccione un paciente", "", "", "", ""))
        self.tree_pacientes_historial.bind("<<TreeviewSelect>>", lambda e: self.ver_historial_paciente())

        # Configurar columnas
        col_widths = [40, 90, 110, 140, 140, 100]
        for col, width in zip(columns_his, col_widths):
            self.tree_historial.heading(col, text=col)
            self.tree_historial.column(col, width=width)

        # Scrollbar vertical
        v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree_historial.yview)
        self.tree_historial.configure(yscrollcommand=v_scrollbar.set)

        # Scrollbar horizontal
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.tree_historial.xview)
        self.tree_historial.configure(xscrollcommand=h_scrollbar.set)

        # Grid layout para mejor control
        self.tree_historial.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")

        # Configurar expansión
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Botones del historial
        btn_frame_his = ttk.Frame(right_frame)
        btn_frame_his.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(btn_frame_his, text="Ver Detalles", 
                    command=self.ver_detalles_historial).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_his, text="Editar", 
                    command=self.editar_registro_historial).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_his, text="Eliminar", 
                    command=self.eliminar_registro_historial).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_his, text="Archivos", 
                    command=self.abrir_archivos_paciente).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame_his, text="Exportar PDF", 
                    command=self.exportar_historial_pdf).pack(side=tk.LEFT, padx=2)
        
        # En create_historial_tab, después de los botones existentes:
        ttk.Button(btn_frame_pac, text="Debug", 
command=self.debug_historial).pack(side=tk.LEFT, padx=2)

        # Cargar pacientes iniciales
        self.cargar_pacientes_historial()

        # Vincular selección automática (opcional, quita el comentario si quieres esta funcionalidad)
        # self.tree_pacientes_historial.bind("<<TreeviewSelect>>", lambda e: self.ver_historial_paciente())
    
    def cargar_pacientes_historial(self, buscar_texto=""):
        """Cargar lista de pacientes para historial"""
        # Limpiar treeview
        for item in self.tree_pacientes_historial.get_children():
            self.tree_pacientes_historial.delete(item)
    
        cursor = self.conn.cursor()
    
        if buscar_texto:
            query = """
            SELECT id, nombre, apellido, cedula 
            FROM pacientes 
            WHERE nombre LIKE ? OR apellido LIKE ? OR cedula LIKE ?
            ORDER BY apellido, nombre
            """
            search_term = f"%{buscar_texto}%"
            cursor.execute(query, (search_term, search_term, search_term))
        else:
            query = "SELECT id, nombre, apellido, cedula FROM pacientes ORDER BY apellido, nombre"
            cursor.execute(query)
    
        pacientes = cursor.fetchall()
    
        if not pacientes:
            # Mostrar mensaje si no hay pacientes
            self.tree_pacientes_historial.insert("", tk.END, values=(
                "", "No hay pacientes registrados", "", ""
            ))
        else:
            for paciente in pacientes:
                self.tree_pacientes_historial.insert("", tk.END, values=paciente)

    def ver_historial_paciente(self):
        """Cargar historial del paciente seleccionado"""
        
        try:
            # Verificar si hay selección
            if not self.tree_pacientes_historial.selection():
                # Limpiar información si no hay selección
                self.historial_info_var['paciente_id'].set("")
                self.historial_info_var['nombre_completo'].set("")
                self.historial_info_var['cedula'].set("")
                self.historial_info_var['telefono'].set("")
                self.historial_info_var['edad'].set("")
            
                # Limpiar treeview de historial
                for item in self.tree_historial.get_children():
                    self.tree_historial.delete(item)
            
                # Insertar mensaje
                self.tree_historial.insert("", tk.END, values=(
                    "", "← Seleccione un paciente", "", "", "", ""
                ))
                return
        
            selection = self.tree_pacientes_historial.selection()
            item = self.tree_pacientes_historial.item(selection[0])
            paciente_id = item['values'][0]
        
            # Validar que paciente_id sea un número
            try:
                paciente_id = int(paciente_id)
            except:
                messagebox.showwarning("Error", "ID de paciente no válido")
                return
    
            # Obtener información del paciente
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT nombre, apellido, cedula, fecha_nacimiento, telefono 
                FROM pacientes WHERE id = ?
            """, (paciente_id,))
    
            paciente = cursor.fetchone()
            if not paciente:
                messagebox.showerror("Error", "No se encontró el paciente")
                return
    
            nombre_completo = f"{paciente[0]} {paciente[1]}"
    
            # Actualizar información del paciente en la interfaz
            self.historial_info_var['paciente_id'].set(paciente_id)
            self.historial_info_var['nombre_completo'].set(nombre_completo)
            self.historial_info_var['cedula'].set(paciente[2] or "")
            self.historial_info_var['telefono'].set(paciente[4] or "")
    
            # Calcular edad si hay fecha de nacimiento
            if paciente[3]:
                try:
                    from datetime import datetime
                    nacimiento = datetime.strptime(paciente[3], "%Y-%m-%d")
                    hoy = datetime.now()
                    edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                    self.historial_info_var['edad'].set(f"{edad} años")
                except:
                    self.historial_info_var['edad'].set("")
            else:
                self.historial_info_var['edad'].set("")
    
            # Cargar historial clínico
            self.cargar_registros_historial(paciente_id)
    
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar historial: {str(e)}")
            
        

    def cargar_registros_historial(self, paciente_id):
        """Cargar registros de historial para un paciente"""
        # Limpiar treeview
        for item in self.tree_historial.get_children():
            self.tree_historial.delete(item)
    
        if not paciente_id or paciente_id == "":
            return  # No cargar nada si no hay paciente_id
    
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, fecha, tipo_consulta, diagnostico, tratamiento, dentista
                FROM historial_clinico 
                WHERE paciente_id = ?
                ORDER BY fecha DESC
            """, (paciente_id,))
            registros = cursor.fetchall()
        
            if not registros:
                # Insertar mensaje de que no hay registros
                self.tree_historial.insert("", tk.END, values=(
                    "", "No hay registros", "", "", "", ""
                ))
                return
    
            for registro in registros:
                # Acortar textos largos para visualización
                diag = registro[3][:30] + "..." if registro[3] and len(registro[3]) > 30 else (registro[3] or "")
                trat = registro[4][:30] + "..." if registro[4] and len(registro[4]) > 30 else (registro[4] or "")
        
                self.tree_historial.insert("", tk.END, values=(
                    registro[0], registro[1], registro[2], diag, trat, registro[5]
                ))
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar registros: {str(e)}")

    def nuevo_registro_historial(self):
        """Crear nuevo registro de historial"""
        selection = self.tree_pacientes_historial.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un paciente primero")
            return
    
        item = self.tree_pacientes_historial.item(selection[0])
        paciente_id = item['values'][0]
        nombre_paciente = f"{item['values'][1]} {item['values'][2]}"
    
        self.mostrar_formulario_historial(paciente_id, nombre_paciente)

    def mostrar_formulario_historial(self, paciente_id=None, nombre_paciente=None, registro=None):
        """Mostrar formulario para crear/editar registro de historial CON SCROLL"""
        formulario = tk.Toplevel(self.root)
        formulario.title("Nuevo Registro Clínico" if not registro else "Editar Registro Clínico")
        formulario.geometry("850x650")  # Tamaño más manejable
        formulario.transient(self.root)
        formulario.grab_set()
    
        # Configurar grid principal
        formulario.grid_rowconfigure(0, weight=1)  # Contenido con scroll se expande
        formulario.grid_rowconfigure(1, weight=0)  # Botones fijos
        formulario.grid_columnconfigure(0, weight=1)
    
        # === PARTE 1: CONTENIDO CON SCROLL ===
        container = ttk.Frame(formulario)
        container.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 5))
    
        # Crear Canvas y Scrollbar
        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
    
        # Configurar el scroll
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
    
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=810)
        canvas.configure(yscrollcommand=scrollbar.set)
    
        # Empaquetar canvas y scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
        # Ahora usamos scrollable_frame en lugar de main_frame
        main_frame = scrollable_frame
    
        ttk.Label(main_frame, text="REGISTRO CLÍNICO", 
                font=("Arial", 16, "bold")).grid(row=0, column=0, columnspan=4, pady=(0, 20))

        if nombre_paciente:
            ttk.Label(main_frame, text=f"Paciente: {nombre_paciente}", 
                    font=("Arial", 12, "bold")).grid(row=1, column=0, columnspan=4, pady=(0, 15))

        # Variables del formulario
        vars_form = {
            'id': tk.StringVar(value=registro[0] if registro else ""),
            'paciente_id': tk.StringVar(value=paciente_id if paciente_id else (registro[1] if registro else "")),
            'fecha': tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d") if not registro else registro[2]),
            'tipo_consulta': tk.StringVar(value=registro[3] if registro else "Consulta General"),
            'diagnostico': tk.StringVar(value=registro[4] if registro else ""),
            'tratamiento': tk.StringVar(value=registro[5] if registro else ""),
            'medicamentos': tk.StringVar(value=registro[6] if registro else ""),
            'observaciones': tk.StringVar(value=registro[7] if registro else ""),
            'recomendaciones': tk.StringVar(value=registro[8] if registro else ""),
            'proxima_cita': tk.StringVar(value=registro[9] if registro else ""),
            'dentista': tk.StringVar(value=registro[10] if registro else "Dr. Principal"),
            'firma_doctor': tk.StringVar(value=registro[11] if registro and len(registro) > 11 else ""),
            'firma_paciente': tk.StringVar(value=registro[12] if registro and len(registro) > 12 else "")
        }

        # Fila 1: Fecha y Tipo de Consulta
        ttk.Label(main_frame, text="Fecha:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=vars_form['fecha'], width=15).grid(row=2, column=1, sticky=tk.W, pady=5)

        ttk.Label(main_frame, text="Tipo Consulta:").grid(row=2, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        tipo_combo = ttk.Combobox(main_frame, textvariable=vars_form['tipo_consulta'], 
                                values=["Consulta General", "Limpieza", "Extracción", "Endodoncia", 
                                        "Ortodoncia", "Periodoncia", "Cirugía", "Control", "Otro"],
                                 width=20)
        tipo_combo.grid(row=2, column=3, sticky=tk.W, pady=5)

        # Fila 2: Dentista
        ttk.Label(main_frame, text="Dentista:").grid(row=3, column=0, sticky=tk.W, pady=5)
        dentista_combo = ttk.Combobox(main_frame, textvariable=vars_form['dentista'], 
                                    values=["Dr. Principal", "Dra. Asistente", "Dr. Especialista"],
                                    width=20)
        dentista_combo.grid(row=3, column=1, sticky=tk.W, pady=5)

        ttk.Label(main_frame, text="Próxima Cita:").grid(row=3, column=2, sticky=tk.W, pady=5, padx=(20, 0))
        ttk.Entry(main_frame, textvariable=vars_form['proxima_cita'], width=15).grid(row=3, column=3, sticky=tk.W, pady=5)
        
        # Fila 3-4: Diagnóstico (Text grande)
        ttk.Label(main_frame, text="Diagnóstico:").grid(row=4, column=0, sticky=tk.NW, pady=5)
        diag_text = tk.Text(main_frame, width=60, height=4)
        diag_text.grid(row=4, column=1, columnspan=3, sticky=tk.EW, pady=5)
        if registro and registro[4]:
            diag_text.insert("1.0", registro[4])

        # Fila 5-6: Tratamiento
        ttk.Label(main_frame, text="Tratamiento:").grid(row=5, column=0, sticky=tk.NW, pady=5)
        trat_text = tk.Text(main_frame, width=60, height=4)
        trat_text.grid(row=5, column=1, columnspan=3, sticky=tk.EW, pady=5)
        if registro and registro[5]:
            trat_text.insert("1.0", registro[5])
            
        # Fila 7: Medicamentos
        ttk.Label(main_frame, text="Medicamentos:").grid(row=6, column=0, sticky=tk.NW, pady=5)
        med_text = tk.Text(main_frame, width=60, height=3)
        med_text.grid(row=6, column=1, columnspan=3, sticky=tk.EW, pady=5)
        if registro and registro[6]:
            med_text.insert("1.0", registro[6])

        # Fila 8: Observaciones
        ttk.Label(main_frame, text="Observaciones:").grid(row=7, column=0, sticky=tk.NW, pady=5)
        obs_text = tk.Text(main_frame, width=60, height=3)
        obs_text.grid(row=7, column=1, columnspan=3, sticky=tk.EW, pady=5)
        if registro and registro[7]:
            obs_text.insert("1.0", registro[7])

        # Fila 9: Recomendaciones
        ttk.Label(main_frame, text="Recomendaciones:").grid(row=8, column=0, sticky=tk.NW, pady=5)
        rec_text = tk.Text(main_frame, width=60, height=3)
        rec_text.grid(row=8, column=1, columnspan=3, sticky=tk.EW, pady=5)
        if registro and registro[8]:
            rec_text.insert("1.0", registro[8])
            
        # Fila 10: FIRMAS ESCANEADAS
        firmas_frame = ttk.LabelFrame(main_frame, text="Firmas Escaneadas", padding=10)
        firmas_frame.grid(row=9, column=0, columnspan=4, sticky=tk.EW, pady=15)

        # Firma del Doctor
        ttk.Label(firmas_frame, text="Firma del Doctor:", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)

        doctor_frame = ttk.Frame(firmas_frame)
        doctor_frame.grid(row=0, column=1, sticky=tk.W, pady=5, padx=(10, 0))
    
        self.firma_doctor_btn = ttk.Button(doctor_frame, text="📄 Adjuntar Firma", 
                                command=lambda: self.adjuntar_firma('doctor', vars_form))
        self.firma_doctor_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.firma_doctor_status = ttk.Label(doctor_frame, text="No adjuntada", foreground="red")
        self.firma_doctor_status.pack(side=tk.LEFT)

        # Botón para ver firma si existe
        if registro and registro[11]:
            ttk.Button(doctor_frame, text="👁️ Ver", 
                    command=lambda: self.ver_firma_guardada(registro[11], 'doctor')).pack(side=tk.LEFT, padx=5)


        # Firma del Paciente
        ttk.Label(firmas_frame, text="Firma del Paciente:", font=("Arial", 10, "bold")).grid(row=1, column=0, sticky=tk.W, pady=5)

        paciente_frame = ttk.Frame(firmas_frame)
        paciente_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=(10, 0))

        self.firma_paciente_btn = ttk.Button(paciente_frame, text="📄 Adjuntar Firma", 
                                    command=lambda: self.adjuntar_firma('paciente', vars_form))
    
        self.firma_paciente_btn.pack(side=tk.LEFT, padx=(0, 10))
        self.firma_paciente_status = ttk.Label(paciente_frame, text="No adjuntada", foreground="red")
        self.firma_paciente_status.pack(side=tk.LEFT)

        # Botón para ver firma si existe
        if registro and registro[12]:
            ttk.Button(paciente_frame, text="👁️ Ver", 
                command=lambda: self.ver_firma_guardada(registro[12], 'paciente')).pack(side=tk.LEFT, padx=5)

        # Información adicional
        ttk.Label(firmas_frame, 
            text="Formatos aceptados: JPG, PNG, PDF, TIFF\nPuede escanear su firma o usar cámara web", 
            font=("Arial", 8), foreground="#666666").grid(row=2, column=0, columnspan=2, pady=10, sticky=tk.W)

        # Añadir un poco de espacio al final para que no quede tan pegado
        ttk.Frame(main_frame, height=20).grid(row=10, column=0, columnspan=4)

        # === PARTE 2: BOTONES FIJOS (FUERA DEL SCROLL) ===
        btn_container = ttk.Frame(formulario)
        btn_container.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        
        def guardar_registro():
            try:
                cursor = self.conn.cursor()
        
                datos = (
                    vars_form['paciente_id'].get(),
                    vars_form['fecha'].get(),
                    vars_form['tipo_consulta'].get(),
                    diag_text.get("1.0", tk.END).strip(),
                    trat_text.get("1.0", tk.END).strip(),
                    med_text.get("1.0", tk.END).strip(),
                    obs_text.get("1.0", tk.END).strip(),
                    rec_text.get("1.0", tk.END).strip(),
                    vars_form['proxima_cita'].get(),
                    vars_form['dentista'].get()
                )
        
                registro_id = vars_form['id'].get()
        
                if registro_id:  # Editar
                    cursor.execute("""
                        UPDATE historial_clinico 
                        SET paciente_id=?, fecha=?, tipo_consulta=?, diagnostico=?, tratamiento=?,
                            medicamentos=?, observaciones=?, recomendaciones=?, proxima_cita=?, dentista=?
                        WHERE id=?
                    """, datos + (registro_id,))
                    mensaje = "Registro actualizado correctamente"
                else:  # Nuevo
                    cursor.execute("""
                        INSERT INTO historial_clinico 
                        (paciente_id, fecha, tipo_consulta, diagnostico, tratamiento,
                        medicamentos, observaciones, recomendaciones, proxima_cita, dentista)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, datos)
                    mensaje = "Registro creado correctamente"
        
                self.conn.commit()
        
                # Actualizar lista de historial
                paciente_actual = self.historial_info_var['paciente_id'].get()
                if paciente_actual:
                    self.cargar_registros_historial(paciente_actual)
                    formulario.destroy()
                    messagebox.showinfo("Guardado", mensaje)
        
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar:\n{str(e)}")
    
        # Botones más grandes y visibles
        ttk.Button(btn_container, text="💾 GUARDAR", 
                    command=guardar_registro,
                    width=20,
                    style="Accent.TButton").pack(side=tk.LEFT, padx=10)
    
        ttk.Button(btn_container, text="❌ CANCELAR", 
                    command=formulario.destroy,
                    width=20).pack(side=tk.LEFT, padx=10)
    
        # Añadir instrucciones de atajos de teclado
        ttk.Label(btn_container, 
                text="Ctrl+S: Guardar | Esc: Cancelar",
                font=("Arial", 8),
                foreground="gray").pack(side=tk.RIGHT, padx=10)
    
        # Configurar atajos de teclado
        formulario.bind('<Control-s>', lambda e: guardar_registro())
        formulario.bind('<Control-S>', lambda e: guardar_registro())
        formulario.bind('<Escape>', lambda e: formulario.destroy())
    
        # Centrar la ventana en la pantalla
        formulario.update_idletasks()
        width = formulario.winfo_width()
        height = formulario.winfo_height()
        x = (formulario.winfo_screenwidth() // 2) - (width // 2)
        y = (formulario.winfo_screenheight() // 2) - (height // 2)
        formulario.geometry(f'{width}x{height}+{x}+{y}')
    
        # Hacer foco en el primer campo
        tipo_combo.focus_set()
    
        return formulario
    
    def adjuntar_firma(self, tipo, vars_form):
        """Abrir ventana para adjuntar firma escaneada"""
        firma_window = FirmaEscaneadaWindow(self.root, "Adjuntar Firma", tipo)
        self.root.wait_window(firma_window.window)
    
        if firma_window.firma_base64:
            if tipo == 'doctor':
                self.firma_doctor_capturada = firma_window.firma_base64
                self.firma_doctor_extension = getattr(firma_window, 'file_extension', '.jpg')
                self.firma_doctor_status.config(text="✓ Adjuntada", foreground="green")
            else:
                self.firma_paciente_capturada = firma_window.firma_base64
                self.firma_paciente_extension = getattr(firma_window, 'file_extension', '.jpg')
                self.firma_paciente_status.config(text="✓ Adjuntada", foreground="green")
        
            messagebox.showinfo("Firma Adjuntada", f"Firma del {tipo} adjuntada correctamente")

    def abrir_archivo(self, filepath):
        """Abrir archivo con el programa predeterminado"""
        try:
            import platform
            import subprocess
            import os
            
            if platform.system() == 'Windows':
                os.startfile(filepath)
            elif platform.system() == 'Darwin':  # macOS
                subprocess.call(['open', filepath])
            else:  # Linux
                subprocess.call(['xdg-open', filepath])
        except Exception as e:
            # Si no se puede abrir, mostrar la ruta
            logger.warning(f"No se pudo abrir el archivo automáticamente: {e}")
            # No mostrar error al usuario, solo se abrió la ventana de mensaje
            
    def ver_firma_guardada(self, firma_b64, tipo):
        """Ver firma guardada"""
        try:
            import base64
            import tempfile
            
            # Decodificar base64
            img_data = base64.b64decode(firma_b64)
            
            # Guardar como archivo temporal
            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                tmp.write(img_data)
                temp_path = tmp.name
            
            # Preguntar si abrir
            respuesta = messagebox.askyesno(
                "Firma Guardada",
                f"Firma del {tipo} encontrada.\n\n¿Desea abrir la firma?",
                detail="Sí: Abrir imagen\nNo: Cancelar"
            )
            
            if respuesta:
                self.abrir_archivo(temp_path)
            
            # Limpiar archivo temporal después de un tiempo
            import threading
            threading.Timer(10.0, lambda: os.unlink(temp_path) if os.path.exists(temp_path) else None).start()
                
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la firma:\n{str(e)}")
            
    def extraer_imagen_de_pdf(self, pdf_path):
        """Extraer imagen de PDF si es un PDF escaneado"""
        try:
            from pdf2image import convert_from_path
            import tempfile
        
            # Convertir primera página del PDF a imagen
            images = convert_from_path(pdf_path, first_page=1, last_page=1)
        
            if images:
                # Guardar como imagen temporal
                temp_img = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
                images[0].save(temp_img.name, 'JPEG')
                return temp_img.name
        
        except ImportError:
            messagebox.showwarning(
                "PDF a Imagen", 
                "Instale pdf2image para convertir PDFs:\n\n"
                "pip install pdf2image\n"
                "También necesita poppler: https://github.com/oschwartz10612/poppler-windows/releases/"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo convertir PDF:\n{str(e)}")
    
        return None

    def ver_detalles_historial(self):
        """Ver detalles completos de un registro"""
        selection = self.tree_historial.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un registro para ver detalles")
            return

        item = self.tree_historial.item(selection[0])
        registro_id = item['values'][0]

        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM historial_clinico WHERE id = ?", (registro_id,))
        registro = cursor.fetchone()

        if registro:
            # Crear ventana de detalles
            detalles = tk.Toplevel(self.root)
            detalles.title("Detalles del Registro Clínico")
            detalles.geometry("600x500")
    
            main_frame = ttk.Frame(detalles, padding=20)
            main_frame.pack(fill=tk.BOTH, expand=True)
    
            ttk.Label(main_frame, text="DETALLES DEL REGISTRO CLÍNICO", 
                font=("Arial", 14, "bold")).pack(pady=(0, 20))
    
            # Crear frame con scroll para contenido largo
            canvas = tk.Canvas(main_frame)
            scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
    
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
    
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
    
            # Mostrar todos los datos
            campos = [
                ("Fecha:", registro[2]),
                ("Tipo de Consulta:", registro[3]),
                ("Diagnóstico:", registro[4]),
                ("Tratamiento:", registro[5]),
                ("Medicamentos:", registro[6]),
                ("Observaciones:", registro[7]),
                ("Recomendaciones:", registro[8]),
                ("Próxima Cita:", registro[9]),
                ("Dentista:", registro[10]),
                ("Fecha de Registro:", registro[11])
            ]
    
            for i, (label, valor) in enumerate(campos):
                ttk.Label(scrollable_frame, text=label, font=("Arial", 10, "bold")).grid(
                    row=i, column=0, sticky=tk.W, pady=5)
                ttk.Label(scrollable_frame, text=valor or "No especificado", 
                        wraplength=400, justify=tk.LEFT).grid(
                    row=i, column=1, sticky=tk.W, pady=5, padx=10)
    
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
    
            ttk.Button(main_frame, text="Cerrar", command=detalles.destroy).pack(pady=10)


    def editar_registro_historial(self):
        """Editar registro de historial seleccionado"""
        selection = self.tree_historial.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un registro para editar")
            return
        item = self.tree_historial.item(selection[0])
        registro_id = item['values'][0]

        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM historial_clinico WHERE id = ?", (registro_id,))
        registro = cursor.fetchone()

        if registro:
            # Obtener nombre del paciente
            cursor.execute("SELECT nombre, apellido FROM pacientes WHERE id = ?", (registro[1],))
            paciente = cursor.fetchone()
            nombre_paciente = f"{paciente[0]} {paciente[1]}" if paciente else "Paciente"
    
            self.mostrar_formulario_historial(registro[1], nombre_paciente, registro)

    def eliminar_registro_historial(self):
        """Eliminar registro de historial seleccionado"""
        selection = self.tree_historial.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un registro para eliminar")
            return

        item = self.tree_historial.item(selection[0])
        registro_id = item['values'][0]
        fecha = item['values'][1]

        if messagebox.askyesno("Confirmar", f"¿Eliminar registro del {fecha}?"):
            try:
                cursor = self.conn.cursor()
                cursor.execute("DELETE FROM historial_clinico WHERE id = ?", (registro_id,))
                self.conn.commit()
                # Actualizar lista
                paciente_id = self.historial_info_var['paciente_id'].get()
                if paciente_id:
                    self.cargar_registros_historial(paciente_id)
        
                messagebox.showinfo("Eliminado", "Registro eliminado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar:\n{str(e)}")

    def exportar_historial_pdf(self):
        """Exportar historial a PDF incluyendo firmas"""
        
        # DEBUG: Verificar que se llama
        print("DEBUG: exportar_historial_pdf() llamado")
    
        paciente_id = self.historial_info_var['paciente_id'].get()
        if not paciente_id or paciente_id == "":
            messagebox.showwarning("Exportar", "Seleccione un paciente primero")
            return
        
        try:
            
            # Verificar dependencias
            import importlib
        
            # Verificar reportlab
            reportlab_spec = importlib.util.find_spec("reportlab")
            if reportlab_spec is None:
                raise ImportError("reportlab no está instalado")
        
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            
            # Importar módulos necesarios
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.pdfgen import canvas
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch, cm
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
            from reportlab.lib import colors
        
            import datetime
            import os
            import base64
            import io
            import tempfile
            
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Exportando...")
            
            # Obtener datos del paciente
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT nombre, apellido, cedula, fecha_nacimiento, telefono, email, direccion
                FROM pacientes WHERE id = ?
            """, (paciente_id,))
            paciente = cursor.fetchone()

            if not paciente:
                messagebox.showerror("Error", "No se encontró el paciente")
                return

            # Obtener historial clínico SIN FIRMAS (por ahora)
            cursor.execute("""
                SELECT fecha, tipo_consulta, diagnostico, tratamiento, 
                       medicamentos, observaciones, recomendaciones, 
                       proxima_cita, dentista, fecha_registro
                FROM historial_clinico 
                WHERE paciente_id = ?
                ORDER BY fecha DESC
            """, (paciente_id,))
            historial = cursor.fetchall()
            
            # Crear nombre del archivo
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"historial_{paciente[1]}_{timestamp}.pdf"
            
            # Crear directorio exports si no existe
            export_dir = "exports"
            if not os.path.exists(export_dir):
                os.makedirs(export_dir)

            filepath = os.path.join(export_dir, filename)
            
            # Crear el documento PDF
            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=72
            )
            
            # Contenido del PDF
            story = []
            
            # Estilos
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=30,
                alignment=1  # Centrado
            )
            subtitle_style = ParagraphStyle(
                'CustomSubtitle',
                parent=styles['Heading2'],
                fontSize=12,
                spaceAfter=12
            )
            normal_style = styles['Normal']
            
            # 1. Título
            story.append(Paragraph("HISTORIAL CLÍNICO DENTAL", title_style))
            story.append(Spacer(1, 20))
            
            # 2. Información del paciente
            story.append(Paragraph("DATOS DEL PACIENTE", subtitle_style))
            
            # Calcular edad si hay fecha de nacimiento
            edad = ""
            if paciente[3]:  # fecha_nacimiento
                try:
                    nacimiento = datetime.datetime.strptime(paciente[3], "%Y-%m-%d")
                    hoy = datetime.datetime.now()
                    edad_calc = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
                    edad = f" ({edad_calc} años)"
                except:
                    pass

            datos_paciente = [
                f"<b>Nombre:</b> {paciente[0]} {paciente[1]}",
                f"<b>Cédula:</b> {paciente[2]}",
                f"<b>Fecha de Nacimiento:</b> {paciente[3]}{edad}",
                f"<b>Teléfono:</b> {paciente[4] or 'No especificado'}",
                f"<b>Email:</b> {paciente[5] or 'No especificado'}",
                f"<b>Dirección:</b> {paciente[6] or 'No especificado'}"
            ]
    
            for dato in datos_paciente:
                story.append(Paragraph(dato, normal_style))

            story.append(Spacer(1, 20))
            
            # 3. Estadísticas
            cursor.execute("SELECT COUNT(*) FROM citas WHERE paciente_id = ?", (paciente_id,))
            total_citas = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM historial_clinico WHERE paciente_id = ?", (paciente_id,))
            total_registros = cursor.fetchone()[0]
            
            story.append(Paragraph("ESTADÍSTICAS", subtitle_style))
            story.append(Paragraph(f"<b>Total de Citas:</b> {total_citas}", normal_style))
            story.append(Paragraph(f"<b>Total de Registros Clínicos:</b> {total_registros}", normal_style))
            story.append(Spacer(1, 20))
            
            # 4. Historial clínico
            if historial:
                story.append(Paragraph("REGISTROS CLÍNICOS", subtitle_style))
    
                for i, registro in enumerate(historial, 1):
                    story.append(Paragraph(f"<b>Registro #{i} - {registro[0]}</b>", normal_style))
                    story.append(Paragraph(f"<b>Tipo:</b> {registro[1]}", normal_style))
                    story.append(Paragraph(f"<b>Dentista:</b> {registro[8]}", normal_style))
        
                    if registro[2]:  # Diagnóstico
                        story.append(Paragraph(f"<b>Diagnóstico:</b> {registro[2]}", normal_style))
        
                    if registro[3]:  # Tratamiento
                        story.append(Paragraph(f"<b>Tratamiento:</b> {registro[3]}", normal_style))
        
                    if registro[4]:  # Medicamentos
                        story.append(Paragraph(f"<b>Medicamentos:</b> {registro[4]}", normal_style))
        
                    if registro[5]:  # Observaciones
                        story.append(Paragraph(f"<b>Observaciones:</b> {registro[5]}", normal_style))
        
                    if registro[6]:  # Recomendaciones
                        story.append(Paragraph(f"<b>Recomendaciones:</b> {registro[6]}", normal_style))
        
                    if registro[7]:  # Próxima cita
                        story.append(Paragraph(f"<b>Próxima Cita:</b> {registro[7]}", normal_style))
                        
            # 5. Pie de página
            fecha_generacion = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            story.append(Spacer(1, 20))
            story.append(Paragraph(f"<i>Documento generado el: {fecha_generacion}</i>", normal_style))
            story.append(Paragraph("<i>Sistema de Historias Clínicas Dentales</i>", normal_style))
            
            export_dir = "exports"
            if not os.path.exists(export_dir):
                os.makedirs(export_dir)
            
            # Generar el PDF
            doc.build(story)
            
            # Mostrar mensaje de éxito CON BOTÓN DE ABRIR
            respuesta = messagebox.askyesno(
                "PDF Exportado", 
                f"✅ Historial exportado exitosamente a:\n\n{filepath}\n\n"
                f"¿Desea abrir el archivo ahora?",
                detail="Sí: Abrir PDF\nNo: Solo mostrar mensaje"
            )
            
            if respuesta:
                self.abrir_archivo(filepath)
            
        except ImportError as e:
            messagebox.showerror(
                "Error de Dependencia", 
                f"Falta alguna librería:\n\n"
                f"Instálalas con: pip install reportlab Pillow\n\n"
                f"Error: {str(e)}"
            )
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar el PDF:\n\n{str(e)}")    
            
    def actualizar_tabla_historial(self):
        """Actualizar tabla historial_clinico para agregar columnas de firma"""
        try:
            cursor = self.conn.cursor()
        
            # Verificar qué columnas existen
            cursor.execute("PRAGMA table_info(historial_clinico)")
            columnas = [col[1] for col in cursor.fetchall()]
        
            # Columnas de firma que deberían existir
            columnas_a_agregar = []
        
            if 'firma_doctor' not in columnas:
                columnas_a_agregar.append("ADD COLUMN firma_doctor TEXT")
            if 'firma_paciente' not in columnas:
                columnas_a_agregar.append("ADD COLUMN firma_paciente TEXT")
            if 'firma_doctor_ext' not in columnas:
                columnas_a_agregar.append("ADD COLUMN firma_doctor_ext TEXT DEFAULT '.png'")
            if 'firma_paciente_ext' not in columnas:
                columnas_a_agregar.append("ADD COLUMN firma_paciente_ext TEXT DEFAULT '.png'")
        
            for columna in columnas_a_agregar:
                try:
                    cursor.execute(f"ALTER TABLE historial_clinico {columna}")
                    logger.info(f"Columna agregada: {columna}")
                except Exception as e:
                    logger.warning(f"No se pudo agregar columna {columna}: {e}")
        
            self.conn.commit()
            if columnas_a_agregar:
                messagebox.showinfo("Base de Datos", f"Tabla actualizada. Se agregaron {len(columnas_a_agregar)} columnas.")
            return True
        
        except ImportError as e:
            messagebox.showerror(
                "Error de Dependencia", 
                f"Falta alguna librería para PDF:\n\n"
                f"Instálalas con: pip install reportlab Pillow\n\n"
                f"Error: {str(e)}"
            )
            
        
        except Exception as e:
            logger.error(f"Error actualizando tabla historial: {e}")
            messagebox.showerror("Error", f"No se pudo actualizar la tabla:\n{str(e)}")
            return False
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar el PDF:\n\n{str(e)}")
        
    def debug_historial(self):
        """Método de depuración para verificar estado"""
        print("\n=== DEBUG HISTORIAL ===")
        print(f"Tree pacientes existe: {hasattr(self, 'tree_pacientes_historial')}")
        if hasattr(self, 'tree_pacientes_historial'):
            selection = self.tree_pacientes_historial.selection()
            print(f"Selección actual: {selection}")
            if selection:
                item = self.tree_pacientes_historial.item(selection[0])
                print(f"Item seleccionado: {item['values']}")
    
        print(f"Variables historial_info_var: {self.historial_info_var}")
        if self.historial_info_var:
            for key, var in self.historial_info_var.items():
                print(f"  {key}: {var.get()}")
    
        # Verificar conexión a BD
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM pacientes")
        print(f"Total pacientes en BD: {cursor.fetchone()[0]}")
    
        cursor.execute("SELECT COUNT(*) FROM historial_clinico")
        print(f"Total registros históricos en BD: {cursor.fetchone()[0]}")
        print("=== FIN DEBUG ===\n")


    def create_config_tab(self, parent):
        """Pestaña de configuración completa mejorada"""
    
        # Frame principal con scroll
        main_frame = ttk.Frame(parent)
        main_frame.pack(fill=tk.BOTH, expand=True)
    
        # Canvas y scrollbar
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        content_frame = ttk.Frame(canvas)
    
        content_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=content_frame, anchor="nw", width=780)
        canvas.configure(yscrollcommand=scrollbar.set)
    
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
        # Título
        tk.Label(content_frame, text="CONFIGURACIÓN DEL SISTEMA", 
                font=("Arial", 18, "bold"), fg="#0066cc").pack(pady=20)
        
        # ================== SECCIÓN 1: CONFIGURACIÓN DE LA CLÍNICA ==================
        clinic_frame = ttk.LabelFrame(content_frame, text="🏥 Configuración de la Clínica", padding=15)
        clinic_frame.pack(fill=tk.X, padx=20, pady=10)
    
        # Variables para guardar configuración
        self.config_vars = {
            'clinic_name': tk.StringVar(),
            'dentists': tk.StringVar(),
            'consult_types': tk.StringVar(),
            'clinic_address': tk.StringVar(),
            'clinic_phone': tk.StringVar(),
            'clinic_email': tk.StringVar()
        }
    
        # Cargar configuración existente si hay
        self.load_clinic_config()
    
        # Grid para campos de la clínica
        clinic_grid = ttk.Frame(clinic_frame)
        clinic_grid.pack(fill=tk.X)
    
        # Fila 1: Nombre y Dirección
        ttk.Label(clinic_grid, text="Nombre de la Clínica:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(clinic_grid, textvariable=self.config_vars['clinic_name'], width=35).grid(row=0, column=1, sticky=tk.W, pady=5, padx=(10, 20))
    
        ttk.Label(clinic_grid, text="Dirección:").grid(row=0, column=2, sticky=tk.W, pady=5)
        ttk.Entry(clinic_grid, textvariable=self.config_vars['clinic_address'], width=35).grid(row=0, column=3, sticky=tk.W, pady=5, padx=10)
    
        # Fila 2: Teléfono y Email
        ttk.Label(clinic_grid, text="Teléfono:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(clinic_grid, textvariable=self.config_vars['clinic_phone'], width=35).grid(row=1, column=1, sticky=tk.W, pady=5, padx=(10, 20))
    
        ttk.Label(clinic_grid, text="Email:").grid(row=1, column=2, sticky=tk.W, pady=5)
        ttk.Entry(clinic_grid, textvariable=self.config_vars['clinic_email'], width=35).grid(row=1, column=3, sticky=tk.W, pady=5, padx=10)
    
        # Fila 3: Dentistas
        ttk.Label(clinic_grid, text="Dentistas (separados por coma):").grid(row=2, column=0, sticky=tk.W, pady=5)
        dentists_entry = ttk.Entry(clinic_grid, textvariable=self.config_vars['dentists'], width=35)
        dentists_entry.grid(row=2, column=1, sticky=tk.W, pady=5, padx=(10, 20), columnspan=3)
    
        # Fila 4: Tipos de consulta
        ttk.Label(clinic_grid, text="Tipos de Consulta (separados por coma):").grid(row=3, column=0, sticky=tk.W, pady=5)
        consult_entry = ttk.Entry(clinic_grid, textvariable=self.config_vars['consult_types'], width=35)
        consult_entry.grid(row=3, column=1, sticky=tk.W, pady=5, padx=(10, 20), columnspan=3)
    
        # Botón para guardar configuración de clínica
        ttk.Button(clinic_frame, text="💾 Guardar Configuración de Clínica", 
                    command=self.save_clinic_config).pack(pady=10)
        
        # ================== SECCIÓN 2: COPIA DE SEGURIDAD ==================
        backup_frame = ttk.LabelFrame(content_frame, text="💾 Copia de Seguridad", padding=15)
        backup_frame.pack(fill=tk.X, padx=20, pady=10)
    
        # Botones de backup
        backup_btn_frame = ttk.Frame(backup_frame)
        backup_btn_frame.pack(fill=tk.X, pady=(0, 10))
    
        ttk.Button(backup_btn_frame, text="📁 Crear Backup Ahora", 
                    command=self.create_backup).pack(side=tk.LEFT, padx=5)
        ttk.Button(backup_btn_frame, text="🔄 Configurar Backup Automático", 
                    command=self.configure_auto_backup).pack(side=tk.LEFT, padx=5)
    
        # Lista de backups existentes
        ttk.Label(backup_frame, text="Backups existentes:", 
                    font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
    
        # Frame para lista y scroll
        list_frame = ttk.Frame(backup_frame)
        list_frame.pack(fill=tk.X, pady=5)
    
        self.backup_listbox = tk.Listbox(list_frame, height=6)
        backup_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.backup_listbox.yview)
        self.backup_listbox.configure(yscrollcommand=backup_scrollbar.set)
    
        self.backup_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        backup_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
        # Cargar lista de backups
        self.load_backup_list()
    
        # Botones para backups
        backup_action_frame = ttk.Frame(backup_frame)
        backup_action_frame.pack(fill=tk.X, pady=5)
    
        ttk.Button(backup_action_frame, text="🔄 Restaurar Backup Seleccionado", 
                    command=self.restore_backup).pack(side=tk.LEFT, padx=2)
        ttk.Button(backup_action_frame, text="🗑️ Eliminar Backup Seleccionado", 
                    command=self.delete_backup).pack(side=tk.LEFT, padx=2)
        ttk.Button(backup_action_frame, text="🔄 Actualizar Lista", 
                    command=self.load_backup_list).pack(side=tk.LEFT, padx=2)
        
        # ================== SECCIÓN 3: EXPORTAR/IMPORTAR DATOS ==================
        export_frame = ttk.LabelFrame(content_frame, text="📊 Exportar/Importar Datos", padding=15)
        export_frame.pack(fill=tk.X, padx=20, pady=10)
    
        # Botones de exportación
        ttk.Button(export_frame, text="📋 Exportar Pacientes a CSV", 
                    command=self.export_patients_csv).pack(fill=tk.X, pady=2)
        ttk.Button(export_frame, text="📋 Importar Pacientes desde CSV", 
                    command=self.import_patients_csv).pack(fill=tk.X, pady=2)
        ttk.Button(export_frame, text="📅 Exportar Citas a Excel", 
                    command=self.export_appointments_excel).pack(fill=tk.X, pady=2)
        ttk.Button(export_frame, text="🏥 Exportar Historial Clínico a PDF", 
                    command=self.export_all_historial_pdf).pack(fill=tk.X, pady=2)
        
        # ================== SECCIÓN 4: NOTIFICACIONES ==================
        #notif_frame = ttk.LabelFrame(content_frame, text="🔔 Notificaciones", padding=15)
        #notif_frame.pack(fill=tk.X, padx=20, pady=10)
    
        # Variables para checkboxes
        #self.notif_vars = {
        #    'email_notif': tk.BooleanVar(value=True),
        #    'sms_notif': tk.BooleanVar(value=False),
        #    'reminder_hours': tk.IntVar(value=24)
        #}
    
        # Checkboxes
        #ttk.Checkbutton(notif_frame, text="Notificaciones por Email", 
        #                variable=self.notif_vars['email_notif']).pack(anchor=tk.W, pady=2)
        #ttk.Checkbutton(notif_frame, text="Notificaciones por SMS", 
        #               variable=self.notif_vars['sms_notif']).pack(anchor=tk.W, pady=2)
    
        # Horas de recordatorio
        #reminder_frame = ttk.Frame(notif_frame)
        #reminder_frame.pack(fill=tk.X, pady=10)
    
        #ttk.Label(reminder_frame, text="Recordar citas con anticipación:").pack(side=tk.LEFT)
        #ttk.Spinbox(reminder_frame, textvariable=self.notif_vars['reminder_hours'], 
        #            from_=1, to=168, width=5, increment=1).pack(side=tk.LEFT, padx=5)
        #ttk.Label(reminder_frame, text="horas").pack(side=tk.LEFT)
    
        #ttk.Button(notif_frame, text="💾 Guardar Configuración de Notificaciones", 
                    #command=self.save_notification_config).pack(pady=5)
    
        # ================== SECCIÓN 5: SEGURIDAD ==================
        security_frame = ttk.LabelFrame(content_frame, text="🔒 Seguridad", padding=15)
        security_frame.pack(fill=tk.X, padx=20, pady=10)
    
        #ttk.Button(security_frame, text="🔑 Cambiar Contraseña", 
        #            command=self.change_password).pack(fill=tk.X, pady=2)
        ttk.Button(security_frame, text="📋 Ver Registro de Actividad", 
                    command=self.view_activity_log).pack(fill=tk.X, pady=2)
        #ttk.Button(security_frame, text="👥 Administrar Usuarios", 
                    #command=self.manage_users).pack(fill=tk.X, pady=2)
        
        # ================== SECCIÓN 6: MANTENIMIENTO ==================
        maint_frame = ttk.LabelFrame(content_frame, text="🛠️ Mantenimiento", padding=15)
        maint_frame.pack(fill=tk.X, padx=20, pady=10)
    
        ttk.Button(maint_frame, text="🛠️ Reparar Logs", 
          command=self.reparar_log_file).pack(fill=tk.X, pady=2)
        ttk.Button(maint_frame, text="🧹 Limpiar Logs", 
          command=self.clean_logs).pack(fill=tk.X, pady=2)
        ttk.Button(maint_frame, text="🔧 Optimizar Base de Datos", 
                    command=self.optimize_database).pack(fill=tk.X, pady=2)
        ttk.Button(maint_frame, text="📊 Ver Estadísticas Detalladas", 
                    command=self.show_detailed_statistics).pack(fill=tk.X, pady=2)
        ttk.Button(maint_frame, text="🔄 Reiniciar Sistema", 
                    command=self.reset_system).pack(fill=tk.X, pady=2)
        
        ttk.Button(maint_frame, text="🔧 Test Apertura Archivos", 
          command=self.test_apertura_archivos).pack(fill=tk.X, pady=2)
        
        # ================== SECCIÓN 7: INFORMACIÓN DEL SISTEMA ==================
        info_frame = ttk.LabelFrame(content_frame, text="ℹ️ Información del Sistema", padding=15)
        info_frame.pack(fill=tk.X, padx=20, pady=10)
    
        # Obtener información del sistema
        db_size = self.get_database_size()
        log_size = self.get_logs_size()
        total_patients = self.get_total_patients()
        total_appointments = self.get_total_appointments()
    
        info_text = f"""📁 Base de datos: {os.path.abspath('dental_system.db')}
        💾 Tamaño de BD: {db_size}
        📊 Tamaño de Logs: {log_size}
        👥 Total Pacientes: {total_patients}
        📅 Total Citas: {total_appointments}
        🚀 Versión de la Aplicación: 1.0.0
        🐍 Python: {sys.version.split()[0]}
        📅 Fecha: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"""
    
        tk.Label(info_frame, text=info_text, justify=tk.LEFT, font=("Courier", 9)).pack(anchor=tk.W)
        
        # Frame para los elementos finales (como en la imagen)
        footer_frame = ttk.Frame(content_frame)
        footer_frame.pack(fill=tk.X, padx=20, pady=20)
    
        # Checkbox "Información del Sistema" (a la izquierda)
        self.info_sistema_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(footer_frame, text="Información del Sistema", 
                    variable=self.info_sistema_var,
                    command=self.mostrar_info_sistema).pack(side=tk.LEFT)
    
        # Botón "Sair" (a la derecha) - con estilo rojo para destacar
        btn_sair = ttk.Button(footer_frame, text="Sair", 
                         command=self.on_closing,
                         style="Danger.TButton")
        btn_sair.pack(side=tk.RIGHT)
    
        # Crear estilo para botón rojo
        style = ttk.Style()
        style.configure("Danger.TButton", foreground="red", font=("Arial", 10, "bold"))
    
        # Espacio al final
        ttk.Frame(content_frame, height=20).pack()
        
        # Sección de Información y Licencia
        info_frame = ttk.LabelFrame(parent, text="Información del Sistema")
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(info_frame, text="Sistema Dental v1.0.0", font=("Arial", 10, "bold")).pack(pady=5)
        ttk.Label(info_frame, text="Desarrollado por: Daniel Olivares Perez (TISolucions)").pack()
        
        def mostrar_licencia():
            mensaje_licencia = (
                "Sistema de Historias Clínicas Dentales\n"
                "Versión: 1.0.0\n\n"
                "© 2026 TISolucions - Todos los derechos reservados.\n"
                "Este software está protegido por leyes de derechos de autor."
                " El uso no autorizado está prohibido.\n\n"
                )
            messagebox.showinfo("Licencia y Autoría", mensaje_licencia)

        ttk.Button(info_frame, text="Ver Licencia y Soporte", command=mostrar_licencia).pack(pady=10)
        
    def mostrar_info_sistema(self):
        """Mostrar información del sistema cuando se marca el checkbox"""
        if self.info_sistema_var.get():
            info_window = tk.Toplevel(self.root)
            info_window.title("Información del Sistema")
            info_window.geometry("500x400")
        
            # Obtener información del sistema
            db_size = self.get_database_size()
            log_size = self.get_logs_size()
            total_patients = self.get_total_patients()
            total_appointments = self.get_total_appointments()
        
            info_text = f"""
            SISTEMA DE HISTORIAS CLÍNICAS DENTALES
            ========================================
        
            📊 ESTADÍSTICAS:
            • Total Pacientes: {total_patients}
            • Total Citas: {total_appointments}
            • Tamaño BD: {db_size}
            • Tamaño Logs: {log_size}
        
            📁 DIRECTORIOS:
            • Base de datos: dental_system.db
            • Logs: logs/
            • Backups: backups/
            • Exports: exports/
        
            🔧 VERSIONES:
            • Aplicación: 1.0.0
            • Python: {sys.version.split()[0]}
            • SQLite: {sqlite3.sqlite_version}
        
            📅 ÚLTIMA ACTUALIZACIÓN:
            {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
            """
        
            text_widget = tk.Text(info_window, wrap=tk.WORD, font=("Courier", 10))
            text_widget.insert("1.0", info_text)
            text_widget.configure(state='disabled')
            text_widget.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
            ttk.Button(info_window, text="Cerrar", 
                    command=info_window.destroy).pack(pady=10)
            
    

    # ========== MÉTODOS DE CONFIGURACIÓN MEJORADOS ==========

    def load_clinic_config(self):
        """Cargar configuración de la clínica desde un archivo JSON"""
        config_file = "config/clinic_config.json"
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    for key, value in config.items():
                        if key in self.config_vars:
                            self.config_vars[key].set(value)
        except:
            # Configuración por defecto
            self.config_vars['dentists'].set("Dr. Principal, Dra. Asistente, Dr. Especialista")
            self.config_vars['consult_types'].set("Consulta General, Limpieza, Extracción, Endodoncia, Ortodoncia, Periodoncia, Cirugía, Control")
    
    def save_clinic_config(self):
        """Guardar configuración de la clínica en archivo JSON"""
        try:
            config = {key: var.get() for key, var in self.config_vars.items()}
        
            # Crear directorio config si no existe
            os.makedirs("config", exist_ok=True)
        
            with open("config/clinic_config.json", 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
        
            messagebox.showinfo("Guardado", "Configuración de la clínica guardada correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la configuración:\n{str(e)}")
    
    def configure_auto_backup(self):
        """Configurar backup automático"""
        config_window = tk.Toplevel(self.root)
        config_window.title("Configurar Backup Automático")
        config_window.geometry("400x300")
    
        ttk.Label(config_window, text="Frecuencia de Backup:", font=("Arial", 11, "bold")).pack(pady=10)
    
        frequency_var = tk.StringVar(value="diario")
        frequencies = [("Diario", "diario"), ("Semanal", "semanal"), ("Mensual", "mensual")]
    
        for text, value in frequencies:
            ttk.Radiobutton(config_window, text=text, variable=frequency_var, value=value).pack(anchor=tk.W, padx=50)
    
        ttk.Label(config_window, text="Mantener backups por:").pack(pady=(20, 5))
        keep_var = tk.IntVar(value=30)
        ttk.Spinbox(config_window, textvariable=keep_var, from_=1, to=365, width=10).pack()
        ttk.Label(config_window, text="días").pack()
        
        def save_auto_backup():
            config = {
                "frequency": frequency_var.get(),
                "keep_days": keep_var.get(),
                "enabled": True,
                "last_backup": None
            }
        
            os.makedirs("config", exist_ok=True)
            with open("config/auto_backup.json", 'w') as f:
                json.dump(config, f, indent=4)
        
            messagebox.showinfo("Configurado", "Backup automático configurado correctamente")
            config_window.destroy()
    
        ttk.Button(config_window, text="💾 Guardar Configuración", command=save_auto_backup).pack(pady=20)
        
    def load_backup_list(self):
        """Cargar lista de backups existentes"""
        self.backup_listbox.delete(0, tk.END)
    
        try:
            backup_dir = "backups/database_backups"
            if os.path.exists(backup_dir):
                backups = glob.glob(os.path.join(backup_dir, "*.db"))
                backups.sort(key=os.path.getmtime, reverse=True)
            
                for backup in backups:
                    filename = os.path.basename(backup)
                    size = os.path.getsize(backup)
                    size_str = f"{size/1024/1024:.1f} MB" if size > 1024*1024 else f"{size/1024:.1f} KB"
                    date_str = datetime.datetime.fromtimestamp(os.path.getmtime(backup)).strftime('%d/%m/%Y %H:%M')
                    self.backup_listbox.insert(tk.END, f"{filename} - {size_str} - {date_str}")
        except Exception as e:
            logger.error(f"Error cargando lista de backups: {e}")    
            
    def restore_backup(self):
        """Restaurar backup seleccionado"""
        selection = self.backup_listbox.curselection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un backup para restaurar")
            return
    
        selected = self.backup_listbox.get(selection[0])
        backup_name = selected.split(" - ")[0]
        backup_path = f"backups/database_backups/{backup_name}"
    
        if messagebox.askyesno("Confirmar Restauración", 
                                f"¿Restaurar backup '{backup_name}'?\n\n"
                                f"La base de datos actual será reemplazada."):
            try:
                # Cerrar conexión actual
                self.conn.close()
            
                # Crear backup de la BD actual antes de restaurar
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                current_backup = f"backups/before_restore_{timestamp}.db"
                shutil.copy2("dental_system.db", current_backup)
            
                # Restaurar backup
                shutil.copy2(backup_path, "dental_system.db")
            
                # Reconectar
                self.conn = sqlite3.connect("dental_system.db")
            
                messagebox.showinfo("Restaurado", 
                                    f"Backup restaurado correctamente\n\n"
                                    f"Se creó backup de la BD anterior en:\n{current_backup}")
            
                # Recargar lista
                self.load_backup_list()
            
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo restaurar el backup:\n{str(e)}")
                # Reintentar conexión
                self.conn = sqlite3.connect("dental_system.db")
                
    def delete_backup(self):
        """Eliminar backup seleccionado"""
        selection = self.backup_listbox.curselection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un backup para eliminar")
            return
    
        selected = self.backup_listbox.get(selection[0])
        backup_name = selected.split(" - ")[0]
    
        if messagebox.askyesno("Confirmar Eliminación", 
                                f"¿Eliminar backup '{backup_name}'?\n\n"
                                f"Esta acción no se puede deshacer."):
            try:
                backup_path = f"backups/database_backups/{backup_name}"
                os.remove(backup_path)
                self.load_backup_list()
                messagebox.showinfo("Eliminado", "Backup eliminado correctamente")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar el backup:\n{str(e)}")
                
    def export_patients_csv(self):
        """Exportar pacientes a CSV"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, nombre, apellido, cedula, fecha_nacimiento, 
                        telefono, email, direccion, fecha_registro, notas
                FROM pacientes
                ORDER BY apellido, nombre
            """)
        
            pacientes = cursor.fetchall()
        
            if not pacientes:
                messagebox.showwarning("Sin datos", "No hay pacientes para exportar")
                return
        
            # Crear directorio de exportación
            export_dir = "exports"
            os.makedirs(export_dir, exist_ok=True)
        
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{export_dir}/pacientes_{timestamp}.csv"
        
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # Encabezados
                writer.writerow(['ID', 'Nombre', 'Apellido', 'Cédula', 'Fecha Nacimiento',
                                'Teléfono', 'Email', 'Dirección', 'Fecha Registro', 'Notas'])
                # Datos
                writer.writerows(pacientes)
        
            # Mostrar mensaje de éxito CON BOTÓN DE ABRIR
            respuesta = messagebox.askyesno(
                "CSV Exportado", 
                f"✅ Pacientes exportados exitosamente a:\n\n{filename}\n\n"
                f"¿Desea abrir el archivo ahora?",
                detail="Sí: Abrir CSV\nNo: Solo mostrar mensaje"
            )
            
            if respuesta:
                self.abrir_archivo(filename)
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar:\n{str(e)}")

    def import_patients_csv(self):
        """Importar pacientes desde CSV"""
        from tkinter import filedialog
    
        file_path = filedialog.askopenfilename(
            title="Seleccionar archivo CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
    
        if not file_path:
            return
    
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)  # Saltar encabezados
            
                cursor = self.conn.cursor()
                imported = 0
                skipped = 0
            
                for row in reader:
                    if len(row) >= 9:
                        try:
                            cursor.execute("""
                                INSERT OR IGNORE INTO pacientes 
                                (nombre, apellido, cedula, fecha_nacimiento, telefono, 
                                email, direccion, fecha_registro, notas)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, row[1:])  # Omitir ID
                            imported += 1
                        except:
                            skipped += 1
            
                self.conn.commit()
                messagebox.showinfo("Importado", 
                               f"Pacientes importados: {imported}\n"
                               f"Pacientes omitidos (duplicados): {skipped}")
            
                # Actualizar lista de pacientes
                self.actualizar_lista_pacientes()
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo importar:\n{str(e)}")
            
    def export_appointments_excel(self):
        """Exportar citas a Excel - VERSIÓN SIMPLE (solo abre carpeta)"""
        try:
            # Verificar si openpyxl está instalado
            import importlib
            openpyxl_spec = importlib.util.find_spec("openpyxl")
            if openpyxl_spec is None:
                raise ImportError("openpyxl no está instalado")
    
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment
    
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT c.id, p.nombre || ' ' || p.apellido as paciente,
                        c.fecha, c.hora, c.tipo_cita, c.dentista, c.estado,
                        c.procedimiento, c.notas
                FROM citas c
                LEFT JOIN pacientes p ON c.paciente_id = p.id
                ORDER BY c.fecha, c.hora
            """)
    
            citas = cursor.fetchall()
    
            if not citas:
                messagebox.showwarning("Sin datos", "No hay citas para exportar")
                return
    
            # Crear libro de Excel
            wb = Workbook()
            ws = wb.active
            ws.title = "Citas"
    
            # Encabezados
            headers = ['ID', 'Paciente', 'Fecha', 'Hora', 'Tipo', 'Dentista', 
                        'Estado', 'Procedimiento', 'Notas']
    
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal='center')
    
            # Datos
            for row_idx, cita in enumerate(citas, 2):
                for col_idx, value in enumerate(cita, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)
    
            # Ajustar anchos de columna
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
    
            # Guardar
            export_dir = "exports"
            os.makedirs(export_dir, exist_ok=True)
    
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{export_dir}/citas_{timestamp}.xlsx"
            wb.save(filename)
    
            # VERIFICAR que se creó
            if os.path.exists(filename):
                file_size = os.path.getsize(filename)
                print(f"✅ Excel creado: {filename} ({file_size} bytes)")
            else:
                messagebox.showerror("Error", f"No se pudo crear el archivo:\n{filename}")
                return
    
            # ================================================
            # SOLUCIÓN SIMPLE: Solo abrir carpeta
            # ================================================
        
            # Obtener la ruta completa de la carpeta
            carpeta_completa = os.path.abspath(export_dir)
        
            # Esperar un momento
            import time
            time.sleep(0.5)
        
            # Abrir la carpeta con el Explorador
            try:
                if platform.system() == "Windows":
                    subprocess.run(f'explorer "{carpeta_completa}"', shell=True)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", carpeta_completa])
                else:  # Linux
                    subprocess.run(["xdg-open", carpeta_completa])
            
                # Mostrar mensaje simple
                messagebox.showinfo(
                    "✅ Excel Listo",
                    f"📊 Archivo Excel creado exitosamente!\n\n"
                    f"📂 Carpeta abierta:\n{carpeta_completa}\n\n"
                    f"📄 Archivo: {os.path.basename(filename)}\n\n"
                    f"💡 Haz doble clic en el archivo para abrirlo."
                )
            
            except Exception as e:
                # Si falla abrir la carpeta, mostrar la ruta
                messagebox.showinfo(
                    "✅ Excel Exportado",
                    f"📊 Archivo creado exitosamente!\n\n"
                    f"📍 Ubicación:\n{filename}\n\n"
                    f"💡 Ve manualmente a la carpeta 'exports' y haz doble clic."
                )
    
        except ImportError as e:
            messagebox.showerror(
                "Error de Dependencia", 
                "Para exportar a Excel necesitas instalar openpyxl:\n\n"
                "pip install openpyxl\n\n"
                f"Error: {str(e)}"
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar a Excel:\n{str(e)}")
            
    def test_apertura_archivos(self):
        """Probar apertura de diferentes tipos de archivos"""
        tests = [
            ("test.txt", "Hola mundo\nEste es un test"),
            ("test.html", "<html><body><h1>Test HTML</h1></body></html>")
        ]
    
        for filename, contenido in tests:
            try:
                # Crear archivo de prueba
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(contenido)
            
                print(f"\n🔍 Probando {filename}...")
            
                # Intentar abrir
                if self.abrir_archivo(filename):
                    print(f"✅ {filename} - Apertura EXITOSA")
                else:
                    print(f"❌ {filename} - Apertura FALLIDA")
            
                # Limpiar
                import time
                time.sleep(1)  # Dar tiempo para que se abra
                if os.path.exists(filename):
                    os.remove(filename)
                
            except Exception as e:
                print(f"⚠️ Error en test {filename}: {e}")
    
    def export_all_historial_pdf(self):
        """Exportar todo el historial clínico a PDF - VERSIÓN SIMPLE"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT p.nombre || ' ' || p.apellido as paciente, h.*
                FROM historial_clinico h
                JOIN pacientes p ON h.paciente_id = p.id
                ORDER BY h.fecha DESC
            """)
    
            historiales = cursor.fetchall()
    
            if not historiales:
                messagebox.showwarning("Sin datos", "No hay historiales para exportar")
                return
    
            # Verificar dependencias
            try:
                from reportlab.lib.pagesizes import letter
                from reportlab.pdfgen import canvas
            except ImportError:
                messagebox.showerror(
                    "Error de Dependencia", 
                    "Para exportar a PDF necesitas:\n\n"
                    "pip install reportlab Pillow\n\n"
                    "Luego vuelve a intentar."
                )
                return
    
            # Crear directorio si no existe
            export_dir = "exports"
            os.makedirs(export_dir, exist_ok=True)
    
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{export_dir}/historial_completo_{timestamp}.pdf"
    
            # Crear el PDF
            c = canvas.Canvas(filename, pagesize=letter)
            width, height = letter
    
            y = height - 50
            page_num = 1
    
            c.setFont("Helvetica-Bold", 16)
            c.drawString(50, y, "HISTORIAL CLÍNICO COMPLETO")
            y -= 30
    
            c.setFont("Helvetica", 10)
            c.drawString(50, y, f"Fecha de exportación: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')}")
            y -= 40
    
            for i, historial in enumerate(historiales, 1):
                if y < 100:  # Nueva página
                    c.showPage()
                    c.setFont("Helvetica", 10)
                    y = height - 50
                    page_num += 1
                    c.drawString(50, y, f"Página {page_num}")
                    y -= 30
        
                # Información del registro
                c.setFont("Helvetica-Bold", 12)
                c.drawString(50, y, f"Registro #{i}: {historial[0]} - {historial[2]}")
                y -= 20
        
                c.setFont("Helvetica", 10)
                campos = [
                    f"Tipo: {historial[3]}",
                    f"Dentista: {historial[10]}",
                    f"Diagnóstico: {historial[4][:100]}" if historial[4] else "Diagnóstico: No especificado",
                    f"Tratamiento: {historial[5][:100]}" if historial[5] else "Tratamiento: No especificado"
                ]
        
                for campo in campos:
                    c.drawString(70, y, campo)
                    y -= 15
        
                y -= 20  # Espacio entre registros
    
            c.save()
        
            # ================================================
            # SOLUCIÓN SIMPLE: Solo abrir carpeta
            # ================================================
        
            # Obtener la ruta completa de la carpeta
            carpeta_completa = os.path.abspath(export_dir)
        
            # Esperar un momento
            import time
            time.sleep(0.5)
        
            # Abrir la carpeta con el Explorador
            try:
                if platform.system() == "Windows":
                    subprocess.run(f'explorer "{carpeta_completa}"', shell=True)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.run(["open", carpeta_completa])
                else:  # Linux
                    subprocess.run(["xdg-open", carpeta_completa])
            
                # Mostrar mensaje simple
                messagebox.showinfo(
                    "✅ PDF Listo",
                    f"📄 Archivo PDF creado exitosamente!\n\n"
                    f"📂 Carpeta abierta:\n{carpeta_completa}\n\n"
                    f"📄 Archivo: {os.path.basename(filename)}\n\n"
                    f"💡 Haz doble clic en el archivo para abrirlo."
                )
            
            except Exception as e:
                # Si falla abrir la carpeta, mostrar la ruta
                messagebox.showinfo(
                    "✅ PDF Exportado",
                    f"📄 Archivo creado exitosamente!\n\n"
                    f"📍 Ubicación:\n{filename}\n\n"
                    f"💡 Ve manualmente a la carpeta 'exports' y haz doble clic."
                )
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar el PDF:\n\n{str(e)}")

    def save_notification_config(self):
        """Guardar configuración de notificaciones"""
        try:
            config = {
                "email_notifications": self.notif_vars['email_notif'].get(),
                "sms_notifications": self.notif_vars['sms_notif'].get(),
                "reminder_hours": self.notif_vars['reminder_hours'].get()
            }
        
            os.makedirs("config", exist_ok=True)
            with open("config/notifications.json", 'w') as f:
                json.dump(config, f, indent=4)
        
            messagebox.showinfo("Guardado", "Configuración de notificaciones guardada")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar:\n{str(e)}")
            
    def change_password(self):
        """Cambiar contraseña del sistema"""
        password_window = tk.Toplevel(self.root)
        password_window.title("Cambiar Contraseña")
        password_window.geometry("350x250")
    
        ttk.Label(password_window, text="Cambiar Contraseña", 
                font=("Arial", 14, "bold")).pack(pady=10)
    
        ttk.Label(password_window, text="Contraseña actual:").pack(anchor=tk.W, padx=30)
        current_var = tk.StringVar()
        ttk.Entry(password_window, textvariable=current_var, show="*", width=25).pack(pady=5)
    
        ttk.Label(password_window, text="Nueva contraseña:").pack(anchor=tk.W, padx=30)
        new_var = tk.StringVar()
        ttk.Entry(password_window, textvariable=new_var, show="*", width=25).pack(pady=5)
    
        ttk.Label(password_window, text="Confirmar nueva contraseña:").pack(anchor=tk.W, padx=30)
        confirm_var = tk.StringVar()
        ttk.Entry(password_window, textvariable=confirm_var, show="*", width=25).pack(pady=5)
        
        def save_password():
            if new_var.get() != confirm_var.get():
                messagebox.showerror("Error", "Las contraseñas no coinciden")
                return
        
            if len(new_var.get()) < 6:
                messagebox.showerror("Error", "La contraseña debe tener al menos 6 caracteres")
                return
        
            try:
                # Guardar contraseña hasheada
                import hashlib
                password_hash = hashlib.sha256(new_var.get().encode()).hexdigest()
            
                os.makedirs("config", exist_ok=True)
                with open("config/password.json", 'w') as f:
                    json.dump({"hash": password_hash}, f)
            
                messagebox.showinfo("Éxito", "Contraseña cambiada correctamente")
                password_window.destroy()
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo cambiar la contraseña:\n{str(e)}")
    
        ttk.Button(password_window, text="💾 Cambiar Contraseña", 
                    command=save_password).pack(pady=20)
        
    def reparar_log_file(self):
        """Reparar archivo de log con problemas de encoding"""
        log_file = "logs/dental_system.log"
    
        if not os.path.exists(log_file):
            return False
    
        try:
            # Leer el archivo actual
            with open(log_file, 'rb') as f:
                contenido = f.read()
        
            # Intentar decodificar con diferentes codificaciones
            decoded = None
            for encoding in ['latin-1', 'cp1252', 'iso-8859-1', 'utf-8']:
                try:
                    decoded = contenido.decode(encoding)
                    print(f"✅ Archivo está en codificación: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
        
            if decoded is None:
                # Si ninguna funciona, usar replace
                decoded = contenido.decode('utf-8', errors='replace')
        
            # Hacer backup
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = f"{log_file}.backup_{timestamp}"
            shutil.copy2(log_file, backup_file)
        
            # Escribir en UTF-8
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(decoded)
        
            messagebox.showinfo("Log Reparado", 
                          f"Archivo de log reparado.\nBackup creado en:\n{backup_file}")
            return True
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo reparar el log:\n{str(e)}")
            return False
        
    def view_activity_log(self):
        """Ver registro de actividad"""
        log_window = tk.Toplevel(self.root)
        log_window.title("Registro de Actividad")
        log_window.geometry("800x500")

        # Text widget para mostrar logs
        text_widget = tk.Text(log_window, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(log_window, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        try:
            # Leer archivo de log con manejo de encoding
            log_file = "logs/dental_system.log"
            if os.path.exists(log_file):
                # Leer en modo binario primero
                with open(log_file, 'rb') as f:
                    raw_data = f.read()
            
                # Intentar diferentes codificaciones
                try:
                    content = raw_data.decode('utf-8')
                except UnicodeDecodeError:
                    try:
                        # Intentar con codificaciones comunes de Windows/Latin
                        content = raw_data.decode('latin-1')
                    except UnicodeDecodeError:
                        try:
                            content = raw_data.decode('cp1252')
                        except UnicodeDecodeError:
                            # Si todo falla, reemplazar caracteres inválidos
                            content = raw_data.decode('utf-8', errors='replace')
            
                text_widget.insert(tk.END, content)
            else:
                text_widget.insert(tk.END, "No hay registro de actividad disponible.")

            text_widget.configure(state='disabled')

            # Botones
            btn_frame = ttk.Frame(log_window)
            btn_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)

            ttk.Button(btn_frame, text="🔄 Actualizar", 
                command=lambda: self.refresh_log_view(text_widget)).pack(side=tk.LEFT, padx=5)
            ttk.Button(btn_frame, text="💾 Guardar Como", 
                command=lambda: self.save_log_file(text_widget)).pack(side=tk.LEFT, padx=5)
            ttk.Button(btn_frame, text="❌ Cerrar", 
                command=log_window.destroy).pack(side=tk.RIGHT, padx=5)

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el registro:\n{str(e)}")  
    
    def manage_users(self):
        """Administrar usuarios del sistema"""
        messagebox.showinfo("Próximamente", "Esta función estará disponible en la próxima versión")
        
    
    def optimize_database(self):
        """Optimizar base de datos"""
        try:
            cursor = self.conn.cursor()
        
            # Vacuum para optimizar espacio
            cursor.execute("VACUUM")
        
            # Reconstruir índices
            cursor.execute("REINDEX")
        
            self.conn.commit()
        
            messagebox.showinfo("Optimizado", "Base de datos optimizada correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo optimizar la base de datos:\n{str(e)}")

    def show_detailed_statistics(self):
        """Mostrar estadísticas detalladas"""
        try:
            cursor = self.conn.cursor()
        
            stats_window = tk.Toplevel(self.root)
            stats_window.title("Estadísticas Detalladas")
            stats_window.geometry("600x500")
        
            # Frame con scroll
            main_frame = ttk.Frame(stats_window)
            main_frame.pack(fill=tk.BOTH, expand=True)
        
            canvas = tk.Canvas(main_frame)
            scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
            content_frame = ttk.Frame(canvas)
        
            content_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.create_window((0, 0), window=content_frame, anchor="nw", width=580)
            canvas.configure(yscrollcommand=scrollbar.set)
        
            canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
            # Título
            ttk.Label(content_frame, text="📊 ESTADÍSTICAS DETALLADAS", 
                    font=("Arial", 16, "bold")).pack(pady=20)
        
            # Estadísticas de pacientes
            cursor.execute("SELECT COUNT(*) FROM pacientes")
            total_pacientes = cursor.fetchone()[0]
        
            cursor.execute("SELECT COUNT(DISTINCT paciente_id) FROM citas")
            pacientes_con_citas = cursor.fetchone()[0]
        
            cursor.execute("SELECT COUNT(*) FROM pacientes WHERE fecha_nacimiento IS NOT NULL")
            pacientes_con_nacimiento = cursor.fetchone()[0]
        
            # Estadísticas de citas
            cursor.execute("SELECT COUNT(*) FROM citas")
            total_citas = cursor.fetchone()[0]
        
            cursor.execute("SELECT COUNT(*) FROM citas WHERE estado = 'completada'")
            citas_completadas = cursor.fetchone()[0]
        
            cursor.execute("SELECT COUNT(*) FROM citas WHERE estado = 'programada'")
            citas_programadas = cursor.fetchone()[0]
        
            cursor.execute("SELECT COUNT(*) FROM citas WHERE estado = 'cancelada'")
            citas_canceladas = cursor.fetchone()[0]
        
            # Estadísticas de historial
            cursor.execute("SELECT COUNT(*) FROM historial_clinico")
            total_historial = cursor.fetchone()[0]
        
            cursor.execute("SELECT COUNT(DISTINCT paciente_id) FROM historial_clinico")
            pacientes_con_historial = cursor.fetchone()[0]
        
            # Mostrar estadísticas
            stats_text = f"""
            👥 PACIENTES
            ────────────
            • Total pacientes: {total_pacientes}
            • Pacientes con citas: {pacientes_con_citas}
            • Pacientes con fecha de nacimiento: {pacientes_con_nacimiento}
            • Porcentaje con historial: {(pacientes_con_historial/total_pacientes*100):.1f}%

            📅 CITAS
            ────────
            • Total citas: {total_citas}
            • Citas completadas: {citas_completadas}
            • Citas programadas: {citas_programadas}
            • Citas canceladas: {citas_canceladas}
            • Tasa de completación: {(citas_completadas/total_citas*100 if total_citas > 0 else 0):.1f}%
    
            🏥 HISTORIAL CLÍNICO
            ───────────────────
            • Total registros: {total_historial}
            • Pacientes con historial: {pacientes_con_historial}
            • Promedio por paciente: {(total_historial/pacientes_con_historial if pacientes_con_historial > 0 else 0):.1f}

            📈 ESTADÍSTICAS GENERALES
            ────────────────────────
            • Base de datos: {self.get_database_size()}
            • Logs: {self.get_logs_size()}
            • Fecha del primer registro: {self.get_first_record_date()}
            • Fecha del último registro: {self.get_last_record_date()}
            """
        
            ttk.Label(content_frame, text=stats_text, justify=tk.LEFT, 
                    font=("Courier", 10)).pack(padx=20, pady=10, anchor=tk.W)
        
            # Botón para exportar estadísticas
            ttk.Button(content_frame, text="📊 Exportar Estadísticas a CSV", 
                    command=self.export_statistics_csv).pack(pady=20)
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron cargar las estadísticas:\n{str(e)}")
            
    def reset_system(self):
        """Reiniciar sistema (cuidado)"""
        if messagebox.askyesno("Confirmar Reinicio", 
                                "⚠️ ¿REINICIAR SISTEMA?\n\n"
                                "Esto cerrará la aplicación por completo.\n"
                                "¿Desea continuar?"):
            self.on_closing()
            # En una aplicación real, aquí reiniciarías el proceso
            messagebox.showinfo("Reinicio", "Por favor, vuelva a abrir la aplicación manualmente.")
    
    # ========== MÉTODOS AUXILIARES ==========

    def get_database_size(self):
        """Obtener tamaño de la base de datos"""
        try:
            size = os.path.getsize("dental_system.db")
            if size < 1024:
                return f"{size} bytes"
            elif size < 1024*1024:
                return f"{size/1024:.1f} KB"
            else:
                return f"{size/(1024*1024):.1f} MB"
        except:
            return "N/A"
        
    def get_logs_size(self):
        """Obtener tamaño total de los logs"""
        try:
            total_size = 0
            for log_file in glob.glob("logs/*.log"):
                total_size += os.path.getsize(log_file)
        
            if total_size < 1024:
                return f"{total_size} bytes"
            elif total_size < 1024*1024:
                return f"{total_size/1024:.1f} KB"
            else:
                return f"{total_size/(1024*1024):.1f} MB"
        except:
            return "N/A"
        
    def get_total_patients(self):
        """Obtener total de pacientes"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM pacientes")
            return cursor.fetchone()[0]
        except:
            return 0   

    def get_total_appointments(self):
        """Obtener total de citas"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM citas")
            return cursor.fetchone()[0]
        except:
            return 0
        
    def get_first_record_date(self):
        """Obtener fecha del primer registro"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT MIN(fecha_registro) FROM pacientes")
            fecha = cursor.fetchone()[0]
            return fecha[:10] if fecha else "N/A"
        except:
            return "N/A"
        
    def get_last_record_date(self):
        """Obtener fecha del último registro"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT MAX(fecha_registro) FROM pacientes")
            fecha = cursor.fetchone()[0]
            return fecha[:10] if fecha else "N/A"
        except:
            return "N/A"
        
    def refresh_log_view(self, text_widget):
        """Actualizar vista de logs"""
        try:
            text_widget.configure(state='normal')
            text_widget.delete(1.0, tk.END)

            log_file = "logs/dental_system.log"
            if os.path.exists(log_file):
                # Leer en modo binario primero
                with open(log_file, 'rb') as f:
                    raw_data = f.read()
            
                # Intentar diferentes codificaciones
                try:
                    content = raw_data.decode('utf-8')
                except UnicodeDecodeError:
                    try:
                        content = raw_data.decode('latin-1')
                    except UnicodeDecodeError:
                        try:
                            content = raw_data.decode('cp1252')
                        except UnicodeDecodeError:
                            content = raw_data.decode('utf-8', errors='replace')
            
                text_widget.insert(tk.END, content)

            text_widget.configure(state='disabled')
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo actualizar:\n{str(e)}")
            
    def save_log_file(self, text_widget):
        """Guardar archivo de log"""
        from tkinter import filedialog
    
        file_path = filedialog.asksaveasfilename(
        title="Guardar registro como",
        defaultextension=".log",
        filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")]
        )
    
        if file_path:
            try:
                content = text_widget.get(1.0, tk.END)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                messagebox.showinfo("Guardado", f"Registro guardado en:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar:\n{str(e)}")
    
    def export_statistics_csv(self):
        """Exportar estadísticas a CSV"""
        try:
            cursor = self.conn.cursor()
        
            # Obtener todas las estadísticas
            stats = {
                "total_pacientes": self.get_total_patients(),
                "total_citas": self.get_total_appointments(),
                "total_historial": self.get_total_historial(),
                "db_size": self.get_database_size(),
                "first_record": self.get_first_record_date(),
                "last_record": self.get_last_record_date()
            }
        
            export_dir = "exports"
            os.makedirs(export_dir, exist_ok=True)
        
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{export_dir}/estadisticas_{timestamp}.csv"
        
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Estadística", "Valor"])
                for key, value in stats.items():
                    writer.writerow([key.replace('_', ' ').title(), value])
        
            # Mostrar mensaje de éxito CON BOTÓN DE ABRIR
            respuesta = messagebox.askyesno(
                "CSV Exportado", 
                f"✅ Estadísticas exportadas exitosamente a:\n\n{filename}\n\n"
                f"¿Desea abrir el archivo ahora?",
                detail="Sí: Abrir CSV\nNo: Solo mostrar mensaje"
            )
            
            if respuesta:
                self.abrir_archivo(filename)
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo exportar:\n{str(e)}")
            
    def get_total_historial(self):
        """Obtener total de registros históricos"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM historial_clinico")
            return cursor.fetchone()[0]
        except:
            return 0
    
    def create_backup(self):
        try:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = f"backups/database_backups/dental_system_{timestamp}.db"
            os.makedirs(os.path.dirname(backup_file), exist_ok=True)
            shutil.copy2("dental_system.db", backup_file)
            messagebox.showinfo("Backup", f"Backup creado en:\n{backup_file}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo crear el backup:\n{str(e)}")
    
    def clean_logs(self):
        try:
            logs = glob.glob("logs/*.log")
            for log in logs:
                with open(log, 'w') as f:
                    f.write("")
            messagebox.showinfo("Logs Limpiados", "Archivos de log limpiados correctamente")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudieron limpiar los logs:\n{str(e)}")
    
    def on_closing(self):
        self.conn.close()
        self.root.destroy()
    
    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

class ArchivosWindow:
    """Ventana para gestionar archivos del paciente (fotos, radiografías)"""
    
    def __init__(self, parent, paciente_id, paciente_nombre, conn):
        self.parent = parent
        self.paciente_id = paciente_id
        self.paciente_nombre = paciente_nombre
        self.conn = conn
        
        self.window = tk.Toplevel(parent)
        self.window.title(f"Archivos - {paciente_nombre}")
        self.window.geometry("900x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_interface()
        self.cargar_archivos()
    
    def create_interface(self):
        """Crear interfaz de gestión de archivos"""
        main_frame = ttk.Frame(self.window, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = tk.Label(
            main_frame,
            text=f"ARCHIVOS DEL PACIENTE: {self.paciente_nombre}",
            font=("Arial", 14, "bold"),
            fg="#0066cc"
        )
        title_label.pack(pady=(0, 15))
        
        # Frame para subir archivos
        upload_frame = ttk.LabelFrame(main_frame, text="Subir Nuevo Archivo", padding=10)
        upload_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Controles de subida
        control_frame = ttk.Frame(upload_frame)
        control_frame.pack(fill=tk.X)
        
        # Tipo de archivo
        ttk.Label(control_frame, text="Tipo:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5), pady=5)
        self.tipo_var = tk.StringVar(value="radiografia")
        tipo_combo = ttk.Combobox(control_frame, textvariable=self.tipo_var, 
                                 values=["radiografia", "foto", "documento", "otro"], width=15)
        tipo_combo.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Descripción
        ttk.Label(control_frame, text="Descripción:").grid(row=0, column=2, sticky=tk.W, padx=(20, 5), pady=5)
        self.desc_var = tk.StringVar()
        ttk.Entry(control_frame, textvariable=self.desc_var, width=30).grid(row=0, column=3, sticky=tk.W, pady=5)
        
        # Fecha de captura
        ttk.Label(control_frame, text="Fecha (YYYY-MM-DD):").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=5)
        self.fecha_var = tk.StringVar(value=datetime.date.today().strftime("%Y-%m-%d"))
        ttk.Entry(control_frame, textvariable=self.fecha_var, width=15).grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # Vincular a registro clínico
        ttk.Label(control_frame, text="Vincular a registro:").grid(row=1, column=2, sticky=tk.W, padx=(20, 5), pady=5)
        self.registro_var = tk.StringVar(value="0")  # 0 = no vincular
        registro_combo = ttk.Combobox(control_frame, textvariable=self.registro_var, width=15)
        registro_combo.grid(row=1, column=3, sticky=tk.W, pady=5)
        
        # Cargar registros del paciente
        self.cargar_registros_combo()
        
        # Botones de archivo
        file_frame = ttk.Frame(upload_frame)
        file_frame.pack(fill=tk.X, pady=10)
        
        self.file_path_var = tk.StringVar()
        ttk.Label(file_frame, text="Archivo:").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Entry(file_frame, textvariable=self.file_path_var, width=40).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(file_frame, text="Seleccionar Archivo", 
                  command=self.seleccionar_archivo).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(file_frame, text="Subir", 
                  command=self.subir_archivo, style="Accent.TButton").pack(side=tk.LEFT)
        
        # Lista de archivos
        list_frame = ttk.LabelFrame(main_frame, text="Archivos Existentes", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Treeview para archivos
        columns = ("ID", "Tipo", "Descripción", "Nombre", "Fecha", "Tamaño")
        self.tree_archivos = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        col_widths = [50, 100, 200, 150, 100, 100]
        for col, width in zip(columns, col_widths):
            self.tree_archivos.heading(col, text=col)
            self.tree_archivos.column(col, width=width)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree_archivos.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient=tk.HORIZONTAL, command=self.tree_archivos.xview)
        self.tree_archivos.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Layout con grid
        self.tree_archivos.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Botones de acción
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(btn_frame, text="Ver/Descargar", 
                  command=self.ver_archivo).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Eliminar", 
                  command=self.eliminar_archivo).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Actualizar", 
                  command=self.cargar_archivos).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Cerrar", 
                  command=self.window.destroy).pack(side=tk.RIGHT)
    
    def cargar_registros_combo(self):
        """Cargar registros clínicos del paciente en el combobox"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, fecha, tipo_consulta 
            FROM historial_clinico 
            WHERE paciente_id = ? 
            ORDER BY fecha DESC
        """, (self.paciente_id,))
        
        registros = cursor.fetchall()
        
        # Crear opciones para el combobox
        opciones = ["0: No vincular"]
        for registro in registros:
            opciones.append(f"{registro[0]}: {registro[1]} - {registro[2]}")
        
        # Encontrar y actualizar el combobox
        for widget in self.window.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.LabelFrame):
                        for subchild in child.winfo_children():
                            if isinstance(subchild, ttk.Frame):
                                for combo in subchild.winfo_children():
                                    if isinstance(combo, ttk.Combobox) and combo.cget("width") == 15:
                                        combo["values"] = opciones
                                        break
    
    def seleccionar_archivo(self):
        """Seleccionar archivo del sistema"""
        from tkinter import filedialog
        
        filetypes = [
            ("Imágenes", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif"),
            ("Radiografías", "*.dcm *.dicom"),
            ("Documentos", "*.pdf *.doc *.docx *.txt"),
            ("Todos los archivos", "*.*")
        ]
        
        file_path = filedialog.askopenfilename(
            title="Seleccionar archivo",
            filetypes=filetypes
        )
        
        if file_path:
            self.file_path_var.set(file_path)
    
    def subir_archivo(self):
        """Subir archivo al sistema"""
        file_path = self.file_path_var.get().strip()
        if not file_path or not os.path.exists(file_path):
            messagebox.showwarning("Archivo", "Seleccione un archivo válido")
            return
        
        try:
            # Obtener información del archivo
            nombre_original = os.path.basename(file_path)
            tamanio = os.path.getsize(file_path)
            tipo = self.tipo_var.get()
            descripcion = self.desc_var.get().strip()
            fecha_captura = self.fecha_var.get().strip()
            
            # Determinar registro_id
            registro_val = self.registro_var.get()
            registro_id = None
            if registro_val != "0":
                registro_id = int(registro_val.split(":")[0])
            
            # Crear nombre único para el archivo
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            nombre_base, extension = os.path.splitext(nombre_original)
            nombre_archivo = f"{self.paciente_id}_{timestamp}{extension}"
            
            # Determinar carpeta destino según tipo
            if tipo == "foto":
                carpeta = "assets/archivos_pacientes/fotos"
            elif tipo == "radiografia":
                carpeta = "assets/archivos_pacientes/radiografias"
            elif tipo == "documento":
                carpeta = "assets/archivos_pacientes/documentos"
            else:
                carpeta = "assets/archivos_pacientes"
            
            # Crear carpeta si no existe
            os.makedirs(carpeta, exist_ok=True)
            
            # Ruta completa de destino
            ruta_destino = os.path.join(carpeta, nombre_archivo)
            
            # Copiar archivo
            shutil.copy2(file_path, ruta_destino)
            
            # Guardar en base de datos
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO archivos_pacientes 
                (paciente_id, registro_id, tipo_archivo, descripcion, 
                 nombre_original, nombre_archivo, ruta_archivo, fecha_captura, tamanio)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.paciente_id, registro_id, tipo, descripcion,
                nombre_original, nombre_archivo, ruta_destino, fecha_captura, tamanio
            ))
            
            self.conn.commit()
            
            # Limpiar formulario y actualizar lista
            self.file_path_var.set("")
            self.desc_var.set("")
            self.cargar_archivos()
            
            messagebox.showinfo("Éxito", f"Archivo '{nombre_original}' subido correctamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo subir el archivo:\n{str(e)}")
    
    def cargar_archivos(self):
        """Cargar lista de archivos del paciente"""
        for item in self.tree_archivos.get_children():
            self.tree_archivos.delete(item)
        
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT id, tipo_archivo, descripcion, nombre_original, 
                   fecha_captura, tamanio
            FROM archivos_pacientes 
            WHERE paciente_id = ?
            ORDER BY fecha_subida DESC
        """, (self.paciente_id,))
        
        archivos = cursor.fetchall()
        
        for archivo in archivos:
            # Formatear tamaño
            tamanio = archivo[5]
            if tamanio:
                if tamanio < 1024:
                    tamanio_str = f"{tamanio} B"
                elif tamanio < 1024*1024:
                    tamanio_str = f"{tamanio/1024:.1f} KB"
                else:
                    tamanio_str = f"{tamanio/(1024*1024):.1f} MB"
            else:
                tamanio_str = "N/A"
            
            self.tree_archivos.insert("", tk.END, values=(
                archivo[0],
                archivo[1],
                archivo[2] or "",
                archivo[3],
                archivo[4] or "",
                tamanio_str
            ))
    
    def ver_archivo(self):
        """Ver/descargar archivo seleccionado"""
        selection = self.tree_archivos.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un archivo")
            return
        
        
        item = self.tree_archivos.item(selection[0])
        archivo_id = item['values'][0]
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT nombre_original, ruta_archivo FROM archivos_pacientes WHERE id = ?", (archivo_id,))
        archivo = cursor.fetchone()
        
        if not archivo:
            messagebox.showerror("Error", "Archivo no encontrado")
            return
        
        nombre_original, ruta_archivo = archivo
        
        # Preguntar qué hacer con el archivo
        respuesta = messagebox.askyesnocancel(
            "Archivo",
            f"Archivo: {nombre_original}\n\n¿Qué desea hacer?",
            detail="Sí: Abrir archivo\nNo: Descargar copia\nCancelar: Cancelar"
        )
        
        if respuesta is None:  # Cancelar
            return
        
        try:
            if respuesta:  # Abrir
                import platform
                import subprocess
                
                if platform.system() == 'Windows':
                    os.startfile(ruta_archivo)
                elif platform.system() == 'Darwin':  # macOS
                    subprocess.call(['open', ruta_archivo])
                else:  # Linux
                    subprocess.call(['xdg-open', ruta_archivo])
            else:  # Descargar copia
                from tkinter import filedialog
                
                destino = filedialog.asksaveasfilename(
                    title="Guardar copia como",
                    initialfile=nombre_original,
                    defaultextension=os.path.splitext(nombre_original)[1]
                )
                
                if destino:
                    shutil.copy2(ruta_archivo, destino)
                    messagebox.showinfo("Éxito", f"Archivo guardado en:\n{destino}")
        
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo acceder al archivo:\n{str(e)}")
    
    def eliminar_archivo(self):
        """Eliminar archivo seleccionado"""
        selection = self.tree_archivos.selection()
        if not selection:
            messagebox.showwarning("Seleccionar", "Seleccione un archivo")
            return
        
        item = self.tree_archivos.item(selection[0])
        archivo_id = item['values'][0]
        nombre = item['values'][3]
        
        if not messagebox.askyesno("Confirmar", f"¿Eliminar archivo '{nombre}'?\n\nEsta acción no se puede deshacer."):
            return
        
        try:
            cursor = self.conn.cursor()
            
            # Obtener ruta del archivo
            cursor.execute("SELECT ruta_archivo FROM archivos_pacientes WHERE id = ?", (archivo_id,))
            ruta_archivo = cursor.fetchone()[0]
            
            # Eliminar de la base de datos
            cursor.execute("DELETE FROM archivos_pacientes WHERE id = ?", (archivo_id,))
            
            # Eliminar archivo físico (opcional, comentado por seguridad)
            # if os.path.exists(ruta_archivo):
            #     os.remove(ruta_archivo)
            
            self.conn.commit()
            self.cargar_archivos()
            
            messagebox.showinfo("Eliminado", f"Archivo '{nombre}' eliminado de la base de datos")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar:\n{str(e)}")

def main():
    """Función principal de la aplicación"""
    print("=" * 50)
    print("SISTEMA DE HISTORIAS CLÍNICAS DENTALES")
    print("Versión Tkinter")
    print("=" * 50)
    
    # Verificar dependencias
    if not verificar_dependencias():
        print("❌ Dependencias faltantes. Saliendo...")
        return 1

    
    # Solo muestra si la base de datos existe o no (sin preguntar)
    if os.path.exists("dental_system.db"):
        logger.info("Base de datos existente encontrada")
    else:
        logger.info("Base de datos no encontrada - se creará automáticamente")
    
    if len(sys.argv) > 1 and sys.argv[1] == "--auto-install":
        print("Modo instalación automática activado")
        if install_dependencies():
            print("Dependencias instaladas correctamente")
        else:
            print("Error instalando dependencias")
    
    splash = SplashScreen()
    
    splash.update_status("Configurando entorno...")
    if not setup_directories():
        splash.close()
        messagebox.showerror("Error", "No se pudieron crear los directorios necesarios")
        return 1
    
    splash.update_status("Verificando dependencias...")
    if not check_dependencies():
        splash.close()
        messagebox.showerror(
            "Dependencias Faltantes",
            "Instala las dependencias con:\n\npip install -r requirements.txt\n\n"
            "O ejecuta:\npython main.py --auto-install"
        )
        return 1
    
    splash.update_status("Configurando base de datos...")
    if not setup_database():
        splash.close()
        response = messagebox.askyesno(
            "Configuración de Base de Datos",
            "No se pudo configurar la base de datos.\n\n"
            "¿Desea continuar con una base de datos temporal?"
        )
        if not response:
            return 1
    
    splash.update_status("Cargando interfaz...")
    splash.root.after(1000, splash.close)
    splash.root.mainloop()
    
    try:
        app = MainWindow()
        logger.info("Aplicación iniciada correctamente")
        print("\n" + "=" * 50)
        print("✅ Aplicación iniciada correctamente")
        print("=" * 50)
        app.run()
        return 0
        
    except Exception as e:
        logger.error(f"Error al iniciar aplicación: {e}")
        messagebox.showerror(
            "Error Inesperado",
            f"Ocurrió un error al iniciar la aplicación:\n\n{str(e)}"
        )
        return 1

if __name__ == "__main__":
    sys.exit(main())