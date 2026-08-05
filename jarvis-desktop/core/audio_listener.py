"""
Motor de captura de audio con VAD local y detección de Wake Words.
Procesa la entrada del micrófono por bloques, detecta actividad de voz
y busca palabras de activación sin enviar silencio a la API.
"""

import threading
import queue
import time
import struct
import math
from typing import Optional, Callable

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    print("Advertencia: PyAudio no disponible. El audio se simulará.")

import speech_recognition as sr

from config import WAKE_WORDS, VAD_THRESHOLD


class AudioListener:
    """
    Captura de audio con VAD local y detección de wake words.
    Implementa modo anti-eco (mute sync) cuando el TTS está activo.
    """
    
    def __init__(self, vad_threshold: int = None):
        self.vad_threshold = vad_threshold or VAD_THRESHOLD
        self.is_speaking = False  # Estado anti-eco
        self.is_listening = False
        self.audio_queue = queue.Queue()
        self.listener_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        
        # Callbacks
        self.on_wake_word_detected: Optional[Callable[[str], None]] = None
        self.on_voice_detected: Optional[Callable[[], None]] = None
        self.on_silence_detected: Optional[Callable[[], None]] = None
        
        # Configuración de audio
        self.chunk_size = 1024
        self.sample_rate = 16000
        self.format = pyaudio.paInt16 if PYAUDIO_AVAILABLE else None
        self.channels = 1
        
        self.audio_interface = None
        self.stream = None
        
        # Reconocedor de SpeechRecognition para wake words
        self.recognizer = sr.Recognizer()
        self.microphone = None
    
    def initialize_audio(self) -> bool:
        """Inicializa la interfaz de audio PyAudio."""
        if not PYAUDIO_AVAILABLE:
            return False
        
        try:
            self.audio_interface = pyaudio.PyAudio()
            self.microphone = sr.Microphone(sample_rate=self.sample_rate)
            return True
        except Exception as e:
            print(f"Error inicializando audio: {e}")
            return False
    
    def calculate_rms(self, audio_data: bytes) -> float:
        """Calcula la energía RMS de un bloque de audio."""
        count = len(audio_data) // 2
        format_str = f"{count}h"
        shorts = struct.unpack(format_str, audio_data)
        
        sum_squares = sum(s * s for s in shorts)
        rms = math.sqrt(sum_squares / count) if count > 0 else 0
        return rms
    
    def _detect_wake_word(self, audio_data: bytes) -> Optional[str]:
        """
        Detecta wake words en el audio capturado.
        Retorna la palabra detectada o None.
        """
        if not PYAUDIO_AVAILABLE:
            return None
        
        try:
            # Convertir bytes a AudioData para SpeechRecognition
            audio_obj = sr.AudioData(audio_data, self.sample_rate, 2)
            
            # Usar reconocimiento offline ligero (si disponible)
            # Para producción, considerar usar Vosk o similar para wake words
            text = self.recognizer.recognize_google(audio_obj, language="es-ES").lower()
            
            for wake_word in WAKE_WORDS:
                if wake_word in text:
                    return wake_word
            
        except sr.UnknownValueError:
            pass
        except sr.RequestError:
            pass
        except Exception as e:
            print(f"Error en detección de wake word: {e}")
        
        return None
    
    def start_listening(self) -> None:
        """Inicia el hilo de escucha de audio."""
        if self.listener_thread and self.listener_thread.is_alive():
            return
        
        if not self.initialize_audio():
            print("No se pudo inicializar el audio. Usando modo simulado.")
        
        self.stop_event.clear()
        self.is_listening = True
        self.listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listener_thread.start()
    
    def stop_listening(self) -> None:
        """Detiene el hilo de escucha de audio."""
        self.stop_event.set()
        self.is_listening = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        
        if self.listener_thread:
            self.listener_thread.join(timeout=2.0)
    
    def _listen_loop(self) -> None:
        """Bucle principal de escucha de audio."""
        if not PYAUDIO_AVAILABLE or not self.audio_interface:
            # Modo simulado para desarrollo sin hardware de audio
            self._simulated_listen_loop()
            return
        
        try:
            self.stream = self.audio_interface.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size
            )
            
            silence_start_time = None
            speaking = False
            
            while not self.stop_event.is_set():
                # Modo anti-eco: si estamos hablando, no escuchamos
                if self.is_speaking:
                    time.sleep(0.1)
                    continue
                
                try:
                    audio_data = self.stream.read(self.chunk_size, exception_on_overflow=False)
                    rms = self.calculate_rms(audio_data)
                    
                    # Detección de actividad de voz (VAD)
                    if rms > self.vad_threshold:
                        if not speaking:
                            speaking = True
                            silence_start_time = None
                            if self.on_voice_detected:
                                self.on_voice_detected()
                        
                        # Acumular audio para detección de wake word
                        self.audio_queue.put(audio_data)
                        
                    else:
                        if speaking:
                            # Inicio de silencio
                            if silence_start_time is None:
                                silence_start_time = time.time()
                            
                            # Si el silencio dura más de 1 segundo, consideramos fin de frase
                            if time.time() - silence_start_time > 1.0:
                                speaking = False
                                if self.on_silence_detected:
                                    self.on_silence_detected()
                                
                                # Procesar audio acumulado para wake words
                                accumulated_audio = b""
                                while not self.audio_queue.empty():
                                    accumulated_audio += self.audio_queue.get()
                                
                                if accumulated_audio:
                                    wake_word = self._detect_wake_word(accumulated_audio)
                                    if wake_word and self.on_wake_word_detected:
                                        self.on_wake_word_detected(wake_word)
                                
                                self.audio_queue.queue.clear()
                        
                        elif self.audio_queue.qsize() < 10:  # Mantener buffer mínimo
                            self.audio_queue.put(audio_data)
                
                except Exception as e:
                    print(f"Error leyendo audio: {e}")
                    time.sleep(0.1)
        
        except Exception as e:
            print(f"Error en bucle de escucha: {e}")
        finally:
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
    
    def _simulated_listen_loop(self) -> None:
        """Bucle de escucha simulado para desarrollo sin hardware."""
        while not self.stop_event.is_set():
            if self.is_speaking:
                time.sleep(0.1)
                continue
            
            # Simular detección de voz periódica
            time.sleep(2.0)
            
            if self.on_voice_detected:
                self.on_voice_detected()
            
            time.sleep(1.0)
            
            if self.on_silence_detected:
                self.on_silence_detected()
    
    def get_audio_chunk(self, timeout: float = 0.1) -> Optional[bytes]:
        """Obtiene un chunk de audio de la cola."""
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def set_speaking_state(self, is_speaking: bool) -> None:
        """Establece el estado de habla para el modo anti-eco."""
        self.is_speaking = is_speaking
    
    def clear_audio_queue(self) -> None:
        """Limpia la cola de audio."""
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
