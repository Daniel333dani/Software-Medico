# gui/database_setup_dialog.py
"""
Diálogo para configuración de base de datos
"""
import tkinter as tk
from tkinter import ttk, messagebox
import logging
import os

logger = logging.getLogger(__name__)

class DatabaseSetupDialog:
    """Diálogo para configuración inicial de la base de datos"""
    
    def __init__(self, parent, callback=None):
        """
        Inicializa el diálogo de configuración
        
        Args:
            parent: Ventana padre
            callback: Función a llamar cuando se complete la configuración
        """
        self.parent = parent
        self.callback = callback
        self.result = None
        
        # Crear ventana de diálogo
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Configuración de Base de Datos")
        self.dialog.geometry("500x450")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Centrar en la pantalla
        self.dialog.update_idletasks()
        width = self.dialog.winfo_width()
        height = self.dialog.winfo_height()
        x = (self.dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (height // 2)
        self.dialog.geometry(f'{width}x{height}+{x}+{y}')
        
        # Variables para los campos
        self.db_type = tk.StringVar(value="sqlite")
        self.db_host = tk.StringVar(value="localhost")
        self.db_port = tk.StringVar(value="3306")
        self.db_name = tk.StringVar(value="dental_system")
        self.db_user = tk.StringVar(value="root")
        self.db_password = tk.StringVar()
        
        self._setup_ui()
        
    def _setup_ui(self):
        """Configura la interfaz de usuario"""
        # Frame principal
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Título
        title_label = ttk.Label(
            main_frame,
            text="Configuración de Base de Datos",
            font=("Arial", 14, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        row = 1
        
        # Tipo de base de datos
        ttk.Label(main_frame, text="Tipo de Base de Datos:").grid(
            row=row, column=0, sticky=tk.W, pady=5)
        
        db_type_frame = ttk.Frame(main_frame)
        db_type_frame.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Radiobutton(
            db_type_frame,
            text="SQLite (Recomendado para desarrollo)",
            variable=self.db_type,
            value="sqlite",
            command=self._on_db_type_change
        ).pack(anchor=tk.W)
        
        ttk.Radiobutton(
            db_type_frame,
            text="MySQL",
            variable=self.db_type,
            value="mysql",
            command=self._on_db_type_change
        ).pack(anchor=tk.W, pady=(5, 0))
        
        row += 1
        
        # Host (solo para MySQL)
        self.host_label = ttk.Label(main_frame, text="Host:")
        self.host_label.grid(row=row, column=0, sticky=tk.W, pady=5)
        
        self.host_entry = ttk.Entry(main_frame, textvariable=self.db_host, width=30)
        self.host_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        row += 1
        
        # Puerto (solo para MySQL)
        self.port_label = ttk.Label(main_frame, text="Puerto:")
        self.port_label.grid(row=row, column=0, sticky=tk.W, pady=5)
        
        self.port_entry = ttk.Entry(main_frame, textvariable=self.db_port, width=10)
        self.port_entry.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        row += 1
        
        # Nombre de la base de datos
        ttk.Label(main_frame, text="Nombre de BD:").grid(
            row=row, column=0, sticky=tk.W, pady=5)
        
        self.db_name_entry = ttk.Entry(main_frame, textvariable=self.db_name, width=30)
        self.db_name_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        row += 1
        
        # Usuario (solo para MySQL)
        self.user_label = ttk.Label(main_frame, text="Usuario:")
        self.user_label.grid(row=row, column=0, sticky=tk.W, pady=5)
        
        self.user_entry = ttk.Entry(main_frame, textvariable=self.db_user, width=30)
        self.user_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        row += 1
        
        # Contraseña (solo para MySQL)
        self.password_label = ttk.Label(main_frame, text="Contraseña:")
        self.password_label.grid(row=row, column=0, sticky=tk.W, pady=5)
        
        self.password_entry = ttk.Entry(
            main_frame,
            textvariable=self.db_password,
            width=30,
            show="*"
        )
        self.password_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        
        row += 1
        
        # Mostrar/Ocultar contraseña
        self.show_password_var = tk.BooleanVar(value=False)
        show_password_check = ttk.Checkbutton(
            main_frame,
            text="Mostrar contraseña",
            variable=self.show_password_var,
            command=self._toggle_password_visibility
        )
        show_password_check.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        row += 1
        
        # Separador
        ttk.Separator(main_frame, orient='horizontal').grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=20)
        
        row += 1
        
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=2, pady=(10, 0))
        
        ttk.Button(
            button_frame,
            text="Probar Conexión",
            command=self._test_connection
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Guardar Configuración",
            command=self._save_configuration,
            style="Accent.TButton"
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Usar Configuración por Defecto",
            command=self._use_default
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Cancelar",
            command=self._cancel
        ).pack(side=tk.LEFT, padx=5)
        
        # Configurar columnas
        main_frame.columnconfigure(1, weight=1)
        
        # Inicializar estado según tipo de BD
        self._on_db_type_change()
        
    def _on_db_type_change(self):
        """Habilita/deshabilita campos según el tipo de BD"""
        is_mysql = self.db_type.get() == "mysql"
        
        # Habilitar/deshabilitar campos
        state = "normal" if is_mysql else "disabled"
        
        self.host_label.config(state=state)
        self.host_entry.config(state=state)
        
        self.port_label.config(state=state)
        self.port_entry.config(state=state)
        
        self.user_label.config(state=state)
        self.user_entry.config(state=state)
        
        self.password_label.config(state=state)
        self.password_entry.config(state=state)
        
        # Para SQLite, sugerir nombre de archivo
        if not is_mysql:
            self.db_name.set("dental_system.db")
        else:
            self.db_name.set("dental_system")
            
    def _toggle_password_visibility(self):
        """Muestra u oculta la contraseña"""
        if self.show_password_var.get():
            self.password_entry.config(show="")
        else:
            self.password_entry.config(show="*")
            
    def _test_connection(self):
        """Prueba la conexión a la base de datos"""
        try:
            config = self._get_config_dict()
            
            if config['db_type'] == 'sqlite':
                # Verificar si podemos crear/acceder al archivo SQLite
                db_file = config['db_name']
                test_conn = None
                try:
                    import sqlite3
                    test_conn = sqlite3.connect(db_file)
                    messagebox.showinfo(
                        "Conexión Exitosa",
                        f"Conexión a SQLite establecida correctamente.\n"
                        f"Archivo: {db_file}"
                    )
                finally:
                    if test_conn:
                        test_conn.close()
                        
            elif config['db_type'] == 'mysql':
                # Intentar conexión a MySQL
                try:
                    import pymysql
                    connection = pymysql.connect(
                        host=config['db_host'],
                        port=int(config['db_port']),
                        user=config['db_user'],
                        password=config['db_password'],
                        database=config['db_name'] if config['db_name'] else None
                    )
                    connection.close()
                    messagebox.showinfo(
                        "Conexión Exitosa",
                        f"Conexión a MySQL establecida correctamente.\n"
                        f"Host: {config['db_host']}:{config['db_port']}\n"
                        f"Base de datos: {config['db_name']}"
                    )
                except pymysql.err.OperationalError as e:
                    messagebox.showerror(
                        "Error de Conexión",
                        f"No se pudo conectar a MySQL:\n{str(e)}"
                    )
                    return False
                    
            logger.info("Conexión de prueba exitosa")
            return True
            
        except Exception as e:
            logger.error(f"Error probando conexión: {e}")
            messagebox.showerror(
                "Error",
                f"Error probando conexión:\n{str(e)}"
            )
            return False
            
    def _get_config_dict(self):
        """Obtiene la configuración como diccionario"""
        config = {
            'db_type': self.db_type.get(),
            'db_host': self.db_host.get(),
            'db_port': self.db_port.get(),
            'db_name': self.db_name.get(),
            'db_user': self.db_user.get(),
            'db_password': self.db_password.get()
        }
        return config
        
    def _save_configuration(self):
        """Guarda la configuración"""
        if not self._test_connection():
            return
            
        config = self._get_config_dict()
        
        # Guardar en archivo de configuración
        try:
            config_dir = "config"
            if not os.path.exists(config_dir):
                os.makedirs(config_dir)
                
            config_file = os.path.join(config_dir, "database_config.py")
            
            with open(config_file, 'w', encoding='utf-8') as f:
                f.write('# Configuración de base de datos - Generado automáticamente\n\n')
                f.write('class DatabaseConfig:\n')
                for key, value in config.items():
                    if isinstance(value, str):
                        f.write(f'    {key.upper()} = "{value}"\n')
                    else:
                        f.write(f'    {key.upper()} = {value}\n')
                        
                # Método para obtener cadena de conexión
                f.write('\n    @classmethod\n')
                f.write('    def get_connection_string(cls):\n')
                f.write('        if cls.DB_TYPE == "mysql":\n')
                f.write('            return f"mysql+pymysql://{cls.DB_USER}:{cls.DB_PASSWORD}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"\n')
                f.write('        elif cls.DB_TYPE == "sqlite":\n')
                f.write('            return f"sqlite:///{cls.DB_NAME}"\n')
                f.write('        else:\n')
                f.write('            raise ValueError(f"Tipo de base de datos no soportado: {cls.DB_TYPE}")\n')
                
            logger.info(f"Configuración guardada en {config_file}")
            messagebox.showinfo(
                "Configuración Guardada",
                f"Configuración guardada correctamente en:\n{config_file}"
            )
            
            self.result = config
            self._close_dialog()
            
        except Exception as e:
            logger.error(f"Error guardando configuración: {e}")
            messagebox.showerror(
                "Error",
                f"Error guardando configuración:\n{str(e)}"
            )
            
    def _use_default(self):
        """Usa configuración por defecto (SQLite)"""
        self.db_type.set("sqlite")
        self.db_name.set("dental_system.db")
        self._save_configuration()
        
    def _cancel(self):
        """Cancela la configuración"""
        self.result = None
        self._close_dialog()
        
    def _close_dialog(self):
        """Cierra el diálogo"""
        self.dialog.destroy()
        if self.callback:
            self.callback(self.result)
            
    def show(self):
        """Muestra el diálogo y espera resultado"""
        self.parent.wait_window(self.dialog)
        return self.result


# Función de conveniencia para mostrar el diálogo
def show_database_setup_dialog(parent):
    """
    Muestra el diálogo de configuración de base de datos
    
    Args:
        parent: Ventana padre
        
    Returns:
        dict: Configuración o None si se canceló
    """
    dialog = DatabaseSetupDialog(parent)
    return dialog.show()


if __name__ == "__main__":
    # Prueba del diálogo
    root = tk.Tk()
    root.withdraw()  # Ocultar ventana principal
    
    result = show_database_setup_dialog(root)
    print("Resultado:", result)
    
    root.destroy()