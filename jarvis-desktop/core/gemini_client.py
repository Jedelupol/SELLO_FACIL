"""
Cliente de Google Gemini para JARVIS Desktop.
Gestiona la sesión de chat persistente con memoria continuada y Tool Calling.
"""

import os
from typing import Any, Optional
from google import genai
from google.genai.types import Content, Part, GenerateContentConfig, Tool

from config import GEMINI_API_KEY, MODEL_NAME


class GeminiClient:
    """Cliente para interactuar con la API de Google Gemini."""
    
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY no configurada en las variables de entorno.")
        
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model_name = MODEL_NAME
        self.chat_session = None
        self.tools = None
        
        # System prompt para instruir al modelo
        self.system_instruction = """Eres JARVIS, un asistente de Inteligencia Artificial avanzado de propósito general.
1. Responderás con fluidez, elegancia, concisión y naturalidad a cualquier duda conversacional, consulta general, razonamiento o tarea intelectual.
2. REGLA ESTRICTA DE VOZ: NUNCA utilices emojis, símbolos especiales ni formato Markdown (como *, #, _, ```) en tus respuestas verbales, ya que el texto se procesará en un motor de síntesis de voz.
3. Tienes acceso a herramientas locales y de Google Workspace. Invócalas mediante Tool Calling ÚNICAMENTE cuando el usuario solicite explícitamente una acción en su PC o cuenta."""

    def register_tools(self, tools: list[Tool]) -> None:
        """Registra las herramientas disponibles para Tool Calling."""
        self.tools = tools
    
    def initialize_chat(self) -> None:
        """Inicializa una nueva sesión de chat persistente."""
        config = GenerateContentConfig(
            system_instruction=self.system_instruction,
            tools=self.tools if self.tools else None
        )
        self.chat_session = self.client.chats.create(
            model=self.model_name,
            config=config
        )
    
    def send_message(self, message: str) -> str:
        """
        Envía un mensaje al modelo y retorna la respuesta.
        Mantiene el historial de conversación en la sesión persistente.
        """
        if not self.chat_session:
            self.initialize_chat()
        
        response = self.chat_session.send_message(message)
        
        # Extraer el texto de la respuesta
        if response.text:
            return response.text
        elif response.candidates and response.candidates[0].content.parts:
            # Manejar casos donde la respuesta puede tener múltiples partes
            text_parts = []
            for part in response.candidates[0].content.parts:
                if part.text:
                    text_parts.append(part.text)
            return "".join(text_parts)
        else:
            return "Lo siento, no pude generar una respuesta en este momento."
    
    def send_message_with_tool_response(self, message: str, tool_results: list[dict]) -> str:
        """
        Envía un mensaje junto con resultados de herramientas al modelo.
        """
        if not self.chat_session:
            self.initialize_chat()
        
        # Construir partes con los resultados de las herramientas
        parts = [Part.from_text(text=message)]
        
        for result in tool_results:
            function_response = Part.from_function_response(
                name=result.get("name", "unknown"),
                response={"result": result.get("result", "")}
            )
            parts.append(function_response)
        
        response = self.chat_session.send_message(parts)
        
        if response.text:
            return response.text
        elif response.candidates and response.candidates[0].content.parts:
            text_parts = []
            for part in response.candidates[0].content.parts:
                if part.text:
                    text_parts.append(part.text)
            return "".join(text_parts)
        else:
            return "Lo siento, no pude procesar esa solicitud."
    
    def reset_chat(self) -> None:
        """Reinicia la sesión de chat (borra la memoria)."""
        self.chat_session = None
        self.initialize_chat()
