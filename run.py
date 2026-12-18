#!/usr/bin/env python3
"""
Script para ejecutar el sistema dental fácilmente
"""
import subprocess
import sys
import os

def check_python_version():
    """Verificar versión de Python"""
    if sys.version_info < (3, 8):
        print("❌ Se requiere Python 3.8 o superior")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}")
    return True

def install_dependencies():
    """Instalar dependencias si no están instaladas"""
    try:
        import PyQt5
        import sqlalchemy
        import mysql.connector
        print("✅ Dependencias ya instaladas")
        return True
    except ImportError:
        print("Instalando dependencias...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            print("✅ Dependencias instaladas correctamente")
            return True
        except subprocess.CalledProcessError:
            print("❌ Error instalando dependencias")
            return False

def main():
    """Función principal"""
    print("=" * 50)
    print("SISTEMA DE HISTORIAS CLÍNICAS DENTALES")
    print("=" * 50)
    
    # Verificar Python
    if not check_python_version():
        return 1
    
    # Instalar dependencias si es necesario
    if not install_dependencies():
        return 1
    
    # Ejecutar aplicación
    print("\n🚀 Iniciando aplicación...")
    try:
        from main import main as app_main
        return app_main()
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())