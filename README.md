Sistema de Historias Clínicas Dentales

Aplicación de escritorio desarrollada en Python y Tkinter para la gestión integral de consultorios dentales: pacientes, citas, historiales clínicos con firmas escaneadas, archivos multimedia y reportes.

💡 Proyecto de Portafolio: Software diseñado para demostrar arquitectura de aplicaciones de escritorio locales, manejo de bases de datos relacionales con SQLite, generación automatizada de reportes y procesamiento de imágenes.

Description

El Sistema de Historias Clínicas Dentales es un software local diseñado para facilitar la administración diaria de clínicas odontológicas sin depender de conexión a internet. Utiliza una base de datos SQLite local que se configura automáticamente al iniciar e incluye herramientas de respaldo, restauración y exportación de información en formatos PDF, Excel y CSV.

Características principales

Gestión de Pacientes: Registro, edición, eliminación y búsqueda avanzada por nombre, apellido, cédula o correo electrónico.

Control de Citas: Programación con duración, tipo de consulta, dentista asignado, estado (programada, confirmada, completada, cancelada) y filtros por fecha (hoy, mañana, semana, mes, todas).

Historial Clínico Digital: Registro de diagnósticos, tratamientos, medicamentos, observaciones, recomendaciones y próximas citas.

Firmas Escaneadas: Adjunto de firmas del doctor y del paciente desde archivo (JPG, PNG, PDF, TIFF) o captura directa mediante cámara web.

Gestión de Archivos por Paciente: Subida, organización y descarga de radiografías, fotos clínicas y documentos vinculados al historial.

Exportación y Reportes: Generación de historiales clínicos en PDF (ReportLab), citas en Excel (openpyxl) y pacientes/estadísticas en CSV.

Mantenimiento y Seguridad: Copias de seguridad manuales y configuración de backups automáticos, restauración de base de datos, optimización (VACUUM / REINDEX), visor de logs y estadísticas detalladas.

Configuración de Clínica: Personalización de datos de la clínica, lista de dentistas y tipos de consulta almacenados en JSON.

Getting Started

Dependencies

Sistema Operativo: Windows 10/11 (compatible con macOS y Linux).

Python: 3.8 o superior.

Librerías de Python principales:

reportlab (generación de PDFs)

Pillow (procesamiento y vista previa de imágenes)

openpyxl (exportación de citas a Excel)

Opcionales:

opencv-python (necesario únicamente si se utiliza la función de cámara web para capturar firmas)

pdf2image + Poppler (opcional para convertir PDFs escaneados a imagen)

(Nota: tkinter, sqlite3, json, csv, logging y shutil vienen incluidos en la librería estándar de Python).

Installing

Clona o descarga este repositorio en tu equipo:

git clone https://github.com/Daniel333dani/Software-Medico.git
cd https://github.com/Daniel333dani/Software-Medico


Instala las dependencias necesarias:

pip install -r requirements.txt


(O instala manualmente las básicas con: pip install reportlab Pillow openpyxl)

Estructura del proyecto:

Software Medico/
├── assets/                 # Íconos, exportaciones y archivos de pacientes
│   ├── archivos_pacientes/ # Fotos, radiografías y documentos
│   ├── exports/
│   └── images/
├── backups/                # Copias de seguridad de la base de datos
├── config/                 # Configuración de la clínica en JSON
├── database/
├── gui/
├── logs/                   # Registros de actividad (dental_system.log)
├── tests/
├── utils/
├── main.py                 # Punto de entrada principal
├── requirements.txt        # Dependencias del proyecto
└── LICENSE                 # Licencia del software


Executing program

Para iniciar la aplicación normalmente:

python main.py


Para ejecutar intentando instalar automáticamente las dependencias faltantes:

python main.py --auto-install


Al iniciar por primera vez, el sistema creará automáticamente las carpetas necesarias (logs, backups, assets), la base de datos local dental_system.db y 3 pacientes de ejemplo para pruebas.

Help

Si encuentras algún problema al ejecutar el programa, revisa estos puntos comunes:

Error al exportar PDF o Excel: Asegúrate de tener instaladas las librerías ejecutando:

pip install reportlab Pillow openpyxl


La cámara web no abre para las firmas: Instala OpenCV con:

pip install opencv-python Pillow


Problemas de codificación en el visor de logs: Dentro de la pestaña Configuración → Mantenimiento, utiliza el botón 🛠️ Reparar Logs o 🧹 Limpiar Logs.

Verificar estado de la base de datos: Puedes usar el botón Debug en la pestaña de Historial o consultar el archivo logs/dental_system.log.

Authors & Contact

Daniel Olivares Perez — TISolucions

¿Te interesa este proyecto o quieres contactarme para una oportunidad laboral o desarrollo a medida? ¡Envíame un mensaje directo!

Version History

1.0.0 (2026)

Lanzamiento inicial con módulos de Pacientes, Citas, Historial Clínico, Firmas Escaneadas, Gestión de Archivos y Configuración/Mantenimiento.

License

© 2026 TISolucions - Todos los derechos reservados.

Consulta el archivo LICENSE en este repositorio para más detalles sobre los términos de uso y autoría.

Acknowledgments

Documentación oficial de Python y tkinter.

ReportLab por la generación de documentos PDF.

OpenPyXL por la exportación de hojas de cálculo Excel.

Pillow por el manejo de imágenes y vistas previas.