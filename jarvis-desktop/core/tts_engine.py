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
        
        # Eliminar emojis (rango Unicode de emojis comunes)
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"  # Emoticonos
            "\U0001F300-\U0001F5FF"  # Símbolos y pictogramas
            "\U0001F680-\U0001F6FF"  # Símbolos de transporte y mapa
            "\U0001F700-\U0001F77F"  # Símbolos alquímicos
            "\U0001F780-\U0001F7FF"  # Formas geométricas extendidas
            "\U0001F800-\U0001F8FF"  # Flechas suplementarias
            "\U0001F900-\U0001F9FF"  # Símbolos y pictogramas suplementarios
            "\U0001FA00-\U0001FA6F"  # Símbolos de ajedrez
            "\U0001FA70-\U0001FAFF"  // Símbolos y pictogramas extendidos-A
            "\U00002702-\U000027B0"  // Dingbats
            "\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE
        )
        text = emoji_pattern.sub("", text)
        
        # Eliminar formato Markdown
        # Encabezados (# ## ###)
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
        
        # Negrita (**texto** o __texto__)
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        text = re.sub(r'__(.+?)__', r'\1', text)
        
        # Cursiva (*texto* o _texto_)
        text = re.sub(r'\*(.+?)\*', r'\1', text)
        text = re.sub(r'_(.+?)_', r'\1', text)
        
        # Código inline (`código`)
        text = re.sub(r'`(.+?)`', r'\1', text)
        
        # Bloques de código (```código```)
        text = re.sub(r'```[\s\S]*?```', '', text)
        
        # Enlaces [texto](url)
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
        
        # Imágenes ![alt](url)
        text = re.sub(r'!\[(.+?)\]\(.+?\)', r'\1', text)
        
        # Viñetas y listas (- * •)
        text = re.sub(r'^[\-\*\•]\s*', '', text, flags=re.MULTILINE)
        
        # Números de lista (1. 2. 3.)
        text = re.sub(r'^\d+\.\s*', '', text, flags=re.MULTILINE)
        
        # Barras y separadores
        text = re.sub(r'\|', ' ', text)
        text = re.sub(r'---+', '', text)
        
        # Múltiples espacios
        text = re.sub(r'\s+', ' ', text)
        
        # Espacios al inicio y final
        text = text.strip()
        
        # Reemplazar saltos de línea por puntos para mejor fluidez
        text = re.sub(r'\n', '. ', text)
        
        return text
    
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
        if not self.engine:
            # Modo simulado
            self.is_speaking = True
            if self.on_speaking_started:
                self.on_speaking_started()
            
            # Simular duración basada en longitud del texto
            import time
            duration = len(text.split()) * 0.3  # ~0.3 segundos por palabra
            time.sleep(duration)
            
            if not self.stop_event.is_set():
                self.is_speaking = False
                if self.on_speaking_finished:
                    self.on_speaking_finished()
            return
        
        try:
            self.is_speaking = True
            if self.on_speaking_started:
                self.on_speaking_started()
            
            # Configurar callback para cuando termine de hablar
            def on_end(name, completed):
                if not self.stop_event.is_set():
                    self.is_speaking = False
                    if self.on_speaking_finished:
                        self.on_speaking_finished()
            
            self.engine.connect('end-of-utterance', on_end)
            self.engine.say(text)
            self.engine.runAndWait()
            
        except Exception as e:
            print(f"Error reproduciendo voz: {e}")
            self.is_speaking = False
    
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
