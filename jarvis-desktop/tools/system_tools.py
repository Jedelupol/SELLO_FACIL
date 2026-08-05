"""
Herramientas de sistema para JARVIS Desktop.
Operaciones locales: organización de archivos, temporizadores, apertura de aplicaciones, información del sistema.
"""

import os
import shutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable

from config import DOWNLOADS_PATH


# Almacenamiento de temporizadores activos
active_timers = {}


def organize_downloads() -> str:
    """
    Analiza la carpeta Downloads y clasifica archivos en subcarpetas según su extensión.
    
    Retorna:
        Mensaje de resultado de la operación.
    """
    try:
        downloads_path = Path(DOWNLOADS_PATH)
        
        if not downloads_path.exists():
            return "La carpeta de Descargas no existe."
        
        # Mapeo de extensiones a carpetas
        extension_mapping = {
            '.pdf': 'Documentos',
            '.doc': 'Documentos',
            '.docx': 'Documentos',
            '.txt': 'Documentos',
            '.rtf': 'Documentos',
            '.odt': 'Documentos',
            '.xls': 'Documentos',
            '.xlsx': 'Documentos',
            '.ppt': 'Documentos',
            '.pptx': 'Documentos',
            
            '.jpg': 'Imágenes',
            '.jpeg': 'Imágenes',
            '.png': 'Imágenes',
            '.gif': 'Imágenes',
            '.bmp': 'Imágenes',
            '.svg': 'Imágenes',
            '.webp': 'Imágenes',
            '.ico': 'Imágenes',
            
            '.exe': 'Instaladores',
            '.msi': 'Instaladores',
            '.dmg': 'Instaladores',
            '.pkg': 'Instaladores',
            
            '.zip': 'Archivos Comprimidos',
            '.rar': 'Archivos Comprimidos',
            '.7z': 'Archivos Comprimidos',
            '.tar': 'Archivos Comprimidos',
            '.gz': 'Archivos Comprimidos',
            '.bz2': 'Archivos Comprimidos',
            
            '.mp3': 'Audio',
            '.wav': 'Audio',
            '.flac': 'Audio',
            '.aac': 'Audio',
            '.ogg': 'Audio',
            '.wma': 'Audio',
            '.m4a': 'Audio',
            
            '.mp4': 'Video',
            '.avi': 'Video',
            '.mkv': 'Video',
            '.mov': 'Video',
            '.wmv': 'Video',
            '.flv': 'Video',
            '.webm': 'Video',
        }
        
        files_organized = 0
        errors = 0
        
        for file_path in downloads_path.iterdir():
            if file_path.is_file():
                extension = file_path.suffix.lower()
                category = extension_mapping.get(extension)
                
                if category:
                    # Crear carpeta de categoría si no existe
                    category_path = downloads_path / category
                    category_path.mkdir(exist_ok=True)
                    
                    # Mover archivo
                    dest_path = category_path / file_path.name
                    
                    # Manejar nombres duplicados
                    if dest_path.exists():
                        base_name = file_path.stem
                        counter = 1
                        while dest_path.exists():
                            new_name = f"{base_name}_{counter}{extension}"
                            dest_path = category_path / new_name
                            counter += 1
                    
                    try:
                        shutil.move(str(file_path), str(dest_path))
                        files_organized += 1
                    except Exception as e:
                        errors += 1
                        print(f"Error moviendo {file_path.name}: {e}")
        
        result = f"Se organizaron {files_organized} archivos"
        if errors > 0:
            result += f" con {errors} errores"
        result += " en la carpeta de Descargas."
        
        return result
    
    except Exception as e:
        return f"Error organizando descargas: {str(e)}"


def set_timer(seconds: int, reason: str = "Temporizador completado") -> str:
    """
    Inicia un temporizador asíncrono que notifica al finalizar.
    
    Args:
        seconds: Duración del temporizador en segundos.
        reason: Mensaje o razón del temporizador.
    
    Returns:
        Mensaje de confirmación.
    """
    timer_id = f"timer_{len(active_timers) + 1}_{datetime.now().strftime('%H%M%S')}"
    
    def timer_callback():
        import time
        time.sleep(seconds)
        
        # Remover de temporizadores activos
        if timer_id in active_timers:
            del active_timers[timer_id]
        
        # Notificar completado
        message = f"{reason}. Han pasado {seconds} segundos."
        
        # Callback para notificar a la UI (se establecerá en main.py)
        if 'on_timer_complete' in globals() and on_timer_complete:
            on_timer_complete(message)
        
        print(f"TEMPORIZADOR: {message}")
    
    # Iniciar hilo del temporizador
    timer_thread = threading.Thread(target=timer_callback, daemon=True)
    timer_thread.start()
    
    # Guardar referencia
    active_timers[timer_id] = {
        'thread': timer_thread,
        'reason': reason,
        'seconds': seconds,
        'start_time': datetime.now()
    }
    
    minutes = seconds // 60
    secs = seconds % 60
    return f"Temporizador iniciado: {minutes} minutos y {secs} segundos para '{reason}'."


def open_app(app_name: str) -> str:
    """
    Lanza una aplicación ejecutable en Windows.
    
    Args:
        app_name: Nombre de la aplicación o ruta al ejecutable.
    
    Returns:
        Mensaje de resultado.
    """
    try:
        # Mapeo de nombres comunes a rutas/commands
        app_mappings = {
            'notepad': 'notepad.exe',
            'bloc de notas': 'notepad.exe',
            'calculator': 'calc.exe',
            'calculadora': 'calc.exe',
            'chrome': 'chrome.exe',
            'google chrome': 'chrome.exe',
            'firefox': 'firefox.exe',
            'edge': 'msedge.exe',
            'microsoft edge': 'msedge.exe',
            'word': 'winword.exe',
            'excel': 'excel.exe',
            'powerpoint': 'powerpnt.exe',
            'outlook': 'outlook.exe',
            'teams': 'teams.exe',
            'spotify': 'spotify.exe',
            'steam': 'steam.exe',
            'discord': 'discord.exe',
            'vscode': 'Code.exe',
            'visual studio code': 'Code.exe',
        }
        
        # Buscar mapeo
        executable = app_mappings.get(app_name.lower(), app_name)
        
        # Intentar abrir la aplicación
        if os.path.exists(executable):
            # Ruta completa
            subprocess.Popen([executable])
        else:
            # Buscar en PATH o usar comando directo
            try:
                subprocess.Popen([executable])
            except FileNotFoundError:
                # Intentar con start en Windows
                subprocess.Popen(['start', executable], shell=True)
        
        return f"Abriendo {app_name}..."
    
    except Exception as e:
        return f"No se pudo abrir {app_name}: {str(e)}"


def get_system_info() -> str:
    """
    Retorna información del sistema: hora, fecha y estadísticas básicas.
    
    Returns:
        String con información formateada del sistema.
    """
    now = datetime.now()
    
    info = [
        f"Hora actual: {now.strftime('%H:%M:%S')}",
        f"Fecha: {now.strftime('%d/%m/%Y')}",
        f"Día: {now.strftime('%A')}",
    ]
    
    # Información del sistema operativo
    try:
        import platform
        info.append(f"Sistema: {platform.system()} {platform.release()}")
        info.append(f"Arquitectura: {platform.machine()}")
    except Exception:
        pass
    
    # Uso de CPU (si psutil está disponible)
    try:
        import psutil
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        info.append(f"CPU: {cpu_percent}% de uso")
        info.append(f"Memoria: {memory.percent}% usada ({memory.available / (1024**3):.1f} GB disponibles)")
    except ImportError:
        info.append("Información de recursos no disponible (instalar psutil)")
    
    return ". ".join(info)


def cancel_timer(timer_id: Optional[str] = None) -> str:
    """
    Cancela un temporizador activo.
    
    Args:
        timer_id: ID del temporizador a cancelar. Si es None, cancela todos.
    
    Returns:
        Mensaje de resultado.
    """
    global active_timers
    
    if not active_timers:
        return "No hay temporizadores activos."
    
    if timer_id is None:
        count = len(active_timers)
        active_timers.clear()
        return f"Se cancelaron {count} temporizadores."
    
    if timer_id in active_timers:
        del active_timers[timer_id]
        return f"Temporizador {timer_id} cancelado."
    
    return f"Temporizador {timer_id} no encontrado."


def list_timers() -> str:
    """
    Lista todos los temporizadores activos.
    
    Returns:
        String con lista de temporizadores.
    """
    if not active_timers:
        return "No hay temporizadores activos."
    
    lines = ["Temporizadores activos:"]
    for tid, tdata in active_timers.items():
        elapsed = (datetime.now() - tdata['start_time']).seconds
        remaining = max(0, tdata['seconds'] - elapsed)
        lines.append(f"- {tid}: {remaining}s restantes ({tdata['reason']})")
    
    return "\n".join(lines)


# Callback para notificaciones de temporizador (se establece en main.py)
on_timer_complete: Optional[Callable[[str], None]] = None
