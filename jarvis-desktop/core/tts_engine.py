"""
Motor de Síntesis de Voz (TTS) para JARVIS Desktop.
Procesamiento asíncrono con limpieza de texto y sistema de interrupción (Barge-In).
"""

import threading
import queue
import re
from typing import Optional, Callable

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False
    print("Advertencia: pyttsx3 no disponible. El TTS se simulará.")


class TTSEngine:
    """
    Motor de síntesis de voz asíncrono.
    Limpia el texto de emojis y markdown antes de sintetizar.
    Soporta interrupción inmediata (barge-in).
    """
    
    def __init__(self):
        self.engine = None
        self.speech_thread: Optional[threading.Thread] = None
        self.audio_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.is_speaking = False
        
        # Callbacks
        self.on_speaking_started: Optional[Callable[[], None]] = None
        self.on_speaking_finished: Optional[Callable[[], None]] = None
        
        if PYTTSX3_AVAILABLE:
            self._initialize_engine()
    
    def _initialize_engine(self) -> None:
        """Inicializa el motor pyttsx3."""
        try:
            self.engine = pyttsx3.init()
            
            # Configurar propiedades de voz
            properties = self.engine.getProperty('voices')
            if properties:
                # Intentar usar voz en español si está disponible
                for voice in properties:
                    if 'spanish' in voice.name.lower() or 'es-' in voice.id.lower():
                        self.engine.setProperty('voice', voice.id)
                        break
            
            self.engine.setProperty('rate', 175)  # Velocidad de habla
            self.engine.setProperty('volume', 0.9)  # Volumen (0.0 a 1.0)
            
        except Exception as e:
            print(f"Error inicializando TTS: {e}")
            self.engine = None
    
    def clean_text_for_speech(self, text: str) -> str:
        """
        Limpia el texto eliminando emojis, markdown y símbolos especiales.
        Optimizado para síntesis de voz.
        """
        if not text:
            return ""
        
        # Eliminar emojis y pictogramas Unicode
        text = re.sub(r'[\U00010000-\U0010ffff]', '', text)
        text = re.sub(r'[\u2600-\u27BF]', '', text)
        
        # Eliminar formato Markdown
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'__(.+?)__', r'\1', text)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'_(.+?)_', r'\1', text)
        text = re.sub(r'`(.+?)`', r'\1', text)
        text = re.sub(r'```[\s\S]*?```', '', text)
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
        text = re.sub(r'!\[(.+?)\]\(.+?\)', r'\1', text)
        text = re.sub(r'^[\-\*\•]\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\d+\.\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'\|', ' ', text)
        text = re.sub(r'---+', '', text)
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n', '. ', text)
        
        return text.strip()
    
    def speak(self, text: str) -> None:
        """
        Añade texto a la cola de reproducción de voz.
        Se ejecuta en hilo secundario.
        """
        cleaned_text = self.clean_text_for_speech(text)
        if not cleaned_text:
            return
        
        self.audio_queue.put(cleaned_text)
        
        if not self.speech_thread or not self.speech_thread.is_alive():
            self.stop_event.clear()
            self.speech_thread = threading.Thread(target=self._speech_loop, daemon=True)
            self.speech_thread.start()
    
    def _speech_loop(self) -> None:
        """Bucle principal de reproducción de voz."""
        while not self.stop_event.is_set():
            try:
                text = self.audio_queue.get(timeout=0.5)
                
                if self.stop_event.is_set():
                    break
                
                self._speak_text(text)
                
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error en speech loop: {e}")
        
        self.is_speaking = False
    
    def _speak_text(self, text: str) -> None:
        """Reproduce un texto específico."""
        self.is_speaking = True
        if self.on_speaking_started:
            self.on_speaking_started()

        if not self.engine:
            # Modo simulado
            import time
            duration = len(text.split()) * 0.3
            time.sleep(duration)
        else:
            try:
                self.engine.say(text)
                self.engine.runAndWait()
            except Exception as e:
                print(f"Error reproduciendo voz: {e}")

        if not self.stop_event.is_set():
            self.is_speaking = False
            if self.on_speaking_finished:
                self.on_speaking_finished()
    
    def stop_audio(self) -> None:
        """
        Detiene inmediatamente la reproducción de audio (Barge-In).
        Vacía la cola y detiene el motor de voz.
        """
        self.stop_event.set()
        
        # Vaciar cola
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
        
        # Detener motor
        if self.engine:
            try:
                self.engine.stop()
            except Exception:
                pass
        
        self.is_speaking = False
    
    def set_speaking_state(self, is_speaking: bool) -> None:
        """Establece manualmente el estado de habla."""
        self.is_speaking = is_speaking
    
    def get_is_speaking(self) -> bool:
        """Retorna el estado actual de habla."""
        return self.is_speaking
