"""
JARVIS Desktop - Punto de Entrada Principal.
Aplicación PyQt6 que integra todos los módulos del asistente de voz.
"""

import sys
import os
import threading
from typing import Optional

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer, QObject, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QKeySequence, QShortcut

# Importar configuración
from config import GEMINI_API_KEY, WAKE_WORDS

# Importar módulos core
from core.gemini_client import GeminiClient
from core.audio_listener import AudioListener
from core.tts_engine import TTSEngine

# Importar UI
from ui.floating_widget import FloatingWidget, VisualState

# Importar herramientas
from tools.system_tools import (
    organize_downloads,
    set_timer,
    open_app,
    get_system_info,
    cancel_timer,
    list_timers,
    on_timer_complete
)
from tools.google_tools import (
    create_google_doc,
    create_google_sheet,
    search_google_drive,
    get_file_info,
    share_file
)


class JARVISController(QObject):
    """
    Controlador principal que coordina todos los componentes de JARVIS.
    Maneja la comunicación entre UI, audio, TTS y Gemini en hilos seguros.
    """
    
    # Señales para comunicación thread-safe
    request_state_change = pyqtSignal(VisualState)
    request_speech = pyqtSignal(str)
    request_notification = pyqtSignal(str)
    request_process_voice = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        
        # Componentes principales
        self.gemini_client: Optional[GeminiClient] = None
        self.audio_listener: Optional[AudioListener] = None
        self.tts_engine: Optional[TTSEngine] = None
        self.widget: Optional[FloatingWidget] = None
        
        # Estado interno
        self.is_initialized = False
        self.current_audio_transcript = ""
        
        # Conectar señales
        self._connect_signals()
    
    def _connect_signals(self) -> None:
        """Conecta todas las señales y slots."""
        # Señales de control de estado
        self.request_state_change.connect(self._on_state_change)
        self.request_speech.connect(self._on_speech_request)
        self.request_notification.connect(self._on_notification_request)
        self.request_process_voice.connect(self._on_voice_processed)
    
    def initialize(self) -> bool:
        """Inicializa todos los componentes de JARVIS."""
        try:
            # Verificar API Key
            if not GEMINI_API_KEY or GEMINI_API_KEY == "your_api_key_here":
                print("ADVERTENCIA: GEMINI_API_KEY no configurada. El asistente funcionará en modo limitado.")
            
            # Inicializar cliente Gemini
            if GEMINI_API_KEY and GEMINI_API_KEY != "your_api_key_here":
                self.gemini_client = GeminiClient()
                self._register_tools_with_gemini()
                self.gemini_client.initialize_chat()
                print("Cliente Gemini inicializado correctamente.")
            else:
                print("Modo simulado: Cliente Gemini no disponible.")
            
            # Inicializar motor TTS
            self.tts_engine = TTSEngine()
            self.tts_engine.on_speaking_started = self._on_tts_started
            self.tts_engine.on_speaking_finished = self._on_tts_finished
            
            # Inicializar listener de audio
            self.audio_listener = AudioListener()
            self.audio_listener.on_wake_word_detected = self._on_wake_word
            self.audio_listener.on_voice_detected = self._on_voice_detected
            self.audio_listener.on_silence_detected = self._on_silence_detected
            
            print("Componentes inicializados correctamente.")
            self.is_initialized = True
            return True
        
        except Exception as e:
            print(f"Error inicializando JARVIS: {e}")
            return False
    
    def _register_tools_with_gemini(self) -> None:
        """Registra las herramientas disponibles con Gemini para Tool Calling."""
        if not self.gemini_client:
            return
        
        # Nota: La implementación completa requiere definir las herramientas
        # usando el formato esperado por google-genai
        # Esto es un placeholder para la estructura
        pass
    
    def start(self) -> None:
        """Inicia la escucha de audio."""
        if self.audio_listener:
            self.audio_listener.start_listening()
            print("Escucha de audio iniciada.")
    
    def stop(self) -> None:
        """Detiene todos los componentes."""
        if self.audio_listener:
            self.audio_listener.stop_listening()
        
        if self.tts_engine:
            self.tts_engine.stop_audio()
        
        print("JARVIS detenido.")
    
    # Handlers de eventos de audio
    def _on_wake_word(self, wake_word: str) -> None:
        """Maneja la detección de una palabra de activación."""
        print(f"Wake word detectada: {wake_word}")
        self.request_state_change.emit(VisualState.LISTENING)
        self.current_audio_transcript = ""
        
        # En producción, aquí se activaría el reconocimiento de voz continuo
        # hasta detectar silencio
    
    def _on_voice_detected(self) -> None:
        """Maneja la detección de voz."""
        if self.audio_listener and not self.audio_listener.is_speaking:
            self.request_state_change.emit(VisualState.LISTENING)
    
    def _on_silence_detected(self) -> None:
        """Maneja la detección de silencio (fin de frase)."""
        # Procesar el audio acumulado
        if self.current_audio_transcript:
            self._process_user_input(self.current_audio_transcript)
            self.current_audio_transcript = ""
        
        if self.audio_listener and not self.audio_listener.is_speaking:
            self.request_state_change.emit(VisualState.IDLE)
    
    def _on_tts_started(self) -> None:
        """Callback cuando el TTS comienza a hablar."""
        self.request_state_change.emit(VisualState.SPEAKING)
        
        # Activar modo anti-eco
        if self.audio_listener:
            self.audio_listener.set_speaking_state(True)
    
    def _on_tts_finished(self) -> None:
        """Callback cuando el TTS termina de hablar."""
        self.request_state_change.emit(VisualState.IDLE)
        
        # Desactivar modo anti-eco
        if self.audio_listener:
            self.audio_listener.set_speaking_state(False)
    
    # Handlers de señales UI
    @pyqtSlot(VisualState)
    def _on_state_change(self, state: VisualState) -> None:
        """Actualiza el estado visual del widget."""
        if self.widget:
            if state == VisualState.IDLE:
                self.widget.set_state_idle()
            elif state == VisualState.LISTENING:
                self.widget.set_state_listening()
            elif state == VisualState.THINKING:
                self.widget.set_state_thinking()
            elif state == VisualState.SPEAKING:
                self.widget.set_state_speaking()
    
    @pyqtSlot(str)
    def _on_speech_request(self, text: str) -> None:
        """Ejecuta la síntesis de voz."""
        if self.tts_engine:
            self.tts_engine.speak(text)
    
    @pyqtSlot(str)
    def _on_notification_request(self, text: str) -> None:
        """Muestra una notificación en el widget."""
        if self.widget:
            self.widget.notification_signal.emit(text)
    
    @pyqtSlot(str)
    def _on_voice_processed(self, transcript: str) -> None:
        """Procesa el texto transcrito del usuario."""
        self._handle_user_input(transcript)
    
    # Procesamiento de entrada del usuario
    def process_voice_input(self, transcript: str) -> None:
        """
        Procesa la entrada de voz desde el hilo de audio.
        Thread-safe mediante señal.
        """
        self.request_process_voice.emit(transcript)
    
    def _handle_user_input(self, user_input: str) -> None:
        """Maneja la entrada del usuario y genera respuesta."""
        print(f"Usuario: {user_input}")
        
        # Mostrar estado de pensamiento
        self.request_state_change.emit(VisualState.THINKING)
        
        # Verificar comandos locales primero
        local_response = self._check_local_commands(user_input)
        if local_response:
            self._respond(local_response)
            return
        
        # Consultar a Gemini si está disponible
        if self.gemini_client:
            try:
                response = self.gemini_client.send_message(user_input)
                self._respond(response)
            except Exception as e:
                error_msg = f"Error consultando a Gemini: {str(e)}"
                print(error_msg)
                self._respond("Lo siento, tuve un problema procesando tu solicitud.")
        else:
            # Modo simulado
            simulated_response = self._simulate_response(user_input)
            self._respond(simulated_response)
    
    def _check_local_commands(self, user_input: str) -> Optional[str]:
        """Verifica si la entrada es un comando local."""
        input_lower = user_input.lower()
        
        # Comando: organizar descargas
        if 'organiza' in input_lower and ('descarga' in input_lower or 'downloads' in input_lower):
            return organize_downloads()
        
        # Comando: información del sistema
        if any(word in input_lower for word in ['hora', 'fecha', 'sistema', 'información']):
            if 'sistema' in input_lower or 'información' in input_lower:
                return get_system_info()
        
        # Comando: temporizador
        if 'temporizador' in input_lower or 'alarma' in input_lower or 'avísame' in input_lower:
            # Extraer segundos (simplificado)
            import re
            numbers = re.findall(r'\d+', user_input)
            if numbers:
                seconds = int(numbers[-1])
                reason = user_input
                return set_timer(seconds, reason)
        
        # Comando: abrir aplicación
        if 'abre' in input_lower or 'lanza' in input_lower:
            # Extraer nombre de aplicación (simplificado)
            parts = user_input.lower().split()
            for i, part in enumerate(parts):
                if part in ['abre', 'lanza'] and i + 1 < len(parts):
                    app_name = ' '.join(parts[i + 1:])
                    return open_app(app_name)
        
        return None
    
    def _simulate_response(self, user_input: str) -> str:
        """Genera una respuesta simulada cuando Gemini no está disponible."""
        responses = {
            'hola': 'Hola, soy JARVIS. ¿En qué puedo ayudarte hoy?',
            'buenos días': 'Buenos días. Espero que tengas un excelente día.',
            'buenas tardes': 'Buenas tardes. ¿Cómo estás?',
            'buenas noches': 'Buenas noches. ¿Necesitas algo antes de descansar?',
            'gracias': 'De nada. Estoy aquí para servirte.',
            'quién eres': 'Soy JARVIS, tu asistente personal de inteligencia artificial.',
            'qué puedes hacer': 'Puedo ayudarte con tareas del sistema, responder preguntas, crear documentos y más.',
        }
        
        input_lower = user_input.lower()
        for key, response in responses.items():
            if key in input_lower:
                return response
        
        return "Entiendo. En modo simulado, no puedo procesar consultas complejas. Configura tu API Key de Gemini para respuestas completas."
    
    def _respond(self, response: str) -> None:
        """Envía una respuesta al usuario (TTS y notificación)."""
        print(f"JARVIS: {response}")
        
        # Enviar a TTS
        self.request_speech.emit(response)
        
        # Mostrar notificación
        self.request_notification.emit(response[:50] + "..." if len(response) > 50 else response)
    
    def manual_trigger(self, text: str) -> None:
        """
        Método para activar manualmente procesamiento de texto.
        Útil para testing o activación por teclado.
        """
        self._handle_user_input(text)


def setup_keyboard_shortcut(controller: JARVISController) -> None:
    """Configura atajo de teclado Ctrl+Espacio para activación manual."""
    # Nota: Los atajos de teclado globales requieren configuración adicional
    # Esta es una implementación básica
    pass


def main():
    """Función principal de entrada."""
    # Crear aplicación Qt
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS Desktop")
    app.setOrganizationName("JARVIS")
    
    # Crear widget flotante
    widget = FloatingWidget()
    widget.show()
    
    # Mover widget a una posición inicial (centro-derecha de pantalla)
    screen = app.primaryScreen().geometry()
    widget.move(screen.width() - 250, screen.height() // 2 - 100)
    
    # Crear controlador principal
    controller = JARVISController()
    controller.widget = widget
    
    # Inicializar componentes
    if not controller.initialize():
        print("Error crítico: No se pudo inicializar JARVIS.")
        widget.notification_signal.emit("Error de inicialización")
        sys.exit(1)
    
    # Configurar callback de temporizador
    from tools import system_tools
    system_tools.on_timer_complete = lambda msg: controller._handle_user_input(f"NOTIFICACIÓN: {msg}")
    
    # Iniciar escucha de audio
    controller.start()
    
    # Demo inicial
    QTimer.singleShot(1000, lambda: controller.manual_trigger("Hola"))
    
    # Ejecutar aplicación
    exit_code = app.exec()
    
    # Limpieza
    controller.stop()
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
