"""
Widget flotante vectorial para JARVIS Desktop.
Interfaz gráfica PyQt6 con rostro animado y máquina de estados visuales.
"""

import sys
from enum import Enum
from typing import Optional

from PyQt6.QtWidgets import QWidget, QApplication, QGraphicsDropShadowEffect
from PyQt6.QtCore import Qt, QTimer, QPoint, pyqtSignal, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient, QFont


class VisualState(Enum):
    """Estados visuales del rostro de JARVIS."""
    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"


class FloatingWidget(QWidget):
    """
    Ventana flotante transparente con rostro vectorial animado.
    Soporta arrastre libre y muestra estados mediante animaciones.
    """
    
    # Señales para actualización desde hilos secundarios
    state_changed = pyqtSignal(VisualState)
    notification_signal = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Configuración de ventana transparente y siempre encima
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        
        # Dimensiones del widget
        self.widget_width = 200
        self.widget_height = 200
        self.resize(self.widget_width, self.widget_height)
        
        # Estado actual
        self.current_state = VisualState.IDLE
        self.notification_text = ""
        
        # Variables de animación
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self._on_blink_timer)
        self.blink_timer.start(3000)  # Parpadeo cada 3 segundos
        
        self.is_blinking = False
        self.blink_progress = 0
        
        self.animation_frame = 0
        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(self._on_animation_timer)
        self.animation_timer.start(50)  # 20 FPS
        
        # Posición para arrastre
        self.drag_position: Optional[QPoint] = None
        
        # Efecto de sombra para profundidad
        self.shadow_effect = QGraphicsDropShadowEffect(self)
        self.shadow_effect.setBlurRadius(20)
        self.shadow_effect.setColor(QColor(0, 0, 0, 100))
        self.shadow_effect.setOffset(0, 0)
        self.setGraphicsEffect(self.shadow_effect)
        
        # Colores
        self.eye_base_color = QColor(100, 200, 255)  # Azul claro
        self.eye_glow_color = QColor(0, 150, 255)     # Azul brillante
        self.mouth_color = QColor(80, 180, 240)       # Azul suave
        
        # Conectar señal de estado
        self.state_changed.connect(self._update_state)
        self.notification_signal.connect(self._show_notification)
    
    def _update_state(self, state: VisualState) -> None:
        """Actualiza el estado visual (thread-safe)."""
        self.current_state = state
        self.update()
    
    def _show_notification(self, text: str) -> None:
        """Muestra una notificación temporal."""
        self.notification_text = text
        self.update()
        # Ocultar notificación después de 3 segundos
        QTimer.singleShot(3000, lambda: setattr(self, 'notification_text', ''))
    
    def set_state_idle(self) -> None:
        """Establece estado IDLE."""
        self.state_changed.emit(VisualState.IDLE)
    
    def set_state_listening(self) -> None:
        """Establece estado LISTENING."""
        self.state_changed.emit(VisualState.LISTENING)
    
    def set_state_thinking(self) -> None:
        """Establece estado THINKING."""
        self.state_changed.emit(VisualState.THINKING)
    
    def set_state_speaking(self) -> None:
        """Establece estado SPEAKING."""
        self.state_changed.emit(VisualState.SPEAKING)
    
    def _on_blink_timer(self) -> None:
        """Maneja el temporizador de parpadeo."""
        if self.current_state == VisualState.IDLE and not self.is_blinking:
            self.is_blinking = True
            self.blink_progress = 0
    
    def _on_animation_timer(self) -> None:
        """Maneja el temporizador de animación general."""
        if self.is_blinking:
            self.blink_progress += 0.15
            if self.blink_progress >= 1.0:
                self.is_blinking = False
                self.blink_progress = 0
            self.update()
        
        if self.current_state in [VisualState.THINKING, VisualState.SPEAKING]:
            self.animation_frame = (self.animation_frame + 1) % 360
            self.update()
    
    def paintEvent(self, event) -> None:
        """Dibuja el rostro vectorial de JARVIS."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        
        center_x = self.widget_width // 2
        center_y = self.widget_height // 2
        
        # Dibujar círculo base (contorno del rostro)
        self._draw_face_outline(painter, center_x, center_y)
        
        # Dibujar ojos
        self._draw_eyes(painter, center_x, center_y)
        
        # Dibujar boca
        self._draw_mouth(painter, center_x, center_y)
        
        # Dibujar notificación si existe
        if self.notification_text:
            self._draw_notification(painter, center_x, center_y)
    
    def _draw_face_outline(self, painter: QPainter, cx: int, cy: int) -> None:
        """Dibuja el contorno del rostro."""
        radius = 85
        
        gradient = QRadialGradient(cx, cy, radius)
        gradient.setColorAt(0, QColor(30, 30, 40, 50))
        gradient.setColorAt(1, QColor(10, 10, 20, 20))
        
        painter.setBrush(QBrush(gradient))
        painter.setPen(QPen(QColor(60, 80, 100, 100), 2))
        painter.drawEllipse(QPointF(cx, cy), radius, radius)
    
    def _draw_eyes(self, painter: QPainter, cx: int, cy: int) -> None:
        """Dibuja los ojos con animaciones según el estado."""
        eye_offset_x = 35
        eye_y = cy - 15
        eye_radius = 18
        
        # Factor de parpadeo
        blink_factor = 1.0
        if self.is_blinking:
            # Curva de parpadeo (cerrar y abrir)
            if self.blink_progress < 0.5:
                blink_factor = 1.0 - (self.blink_progress * 2)
            else:
                blink_factor = (self.blink_progress - 0.5) * 2
        
        for side in [-1, 1]:  # Izquierdo y derecho
            eye_x = cx + (side * eye_offset_x)
            
            # Color base del ojo
            base_color = self.eye_base_color
            
            # Efecto glow en estado LISTENING
            if self.current_state == VisualState.LISTENING:
                # Gradiente con resplandor
                gradient = QRadialGradient(eye_x, eye_y, eye_radius * 1.5)
                gradient.setColorAt(0, QColor(100, 220, 255, 255))
                gradient.setColorAt(0.5, self.eye_glow_color)
                gradient.setColorAt(1, QColor(0, 100, 180, 0))
                painter.setBrush(QBrush(gradient))
                
                # Outer glow
                painter.setPen(QPen(self.eye_glow_color, 3))
            elif self.current_state == VisualState.THINKING:
                # Rotación/ánalisis
                angle = self.animation_frame * side
                offset_x = 5 * (angle / 360)
                eye_x += offset_x
                painter.setBrush(QBrush(QColor(150, 200, 255)))
                painter.setPen(QPen(QColor(100, 180, 240), 2))
            elif self.current_state == VisualState.SPEAKING:
                # Animación sincronizada
                modulate = abs(((self.animation_frame * 2 + side * 30) % 60) - 30) / 30
                eye_radius_mod = eye_radius * (0.8 + 0.2 * modulate)
                painter.setBrush(QBrush(QColor(120, 210, 255)))
                painter.setPen(QPen(QColor(80, 170, 230), 2))
                painter.drawEllipse(
                    QPointF(eye_x, eye_y),
                    eye_radius_mod * blink_factor,
                    eye_radius_mod * 0.7 * blink_factor
                )
                continue
            else:  # IDLE
                painter.setBrush(QBrush(base_color))
                painter.setPen(QPen(QColor(80, 160, 200), 2))
            
            # Dibujar ojo (elíptico para parpadeo)
            painter.drawEllipse(
                QPointF(eye_x, eye_y),
                eye_radius * blink_factor,
                eye_radius * 0.7 * blink_factor
            )
    
    def _draw_mouth(self, painter: QPainter, cx: int, cy: int) -> None:
        """Dibuja la boca con animaciones según el estado."""
        mouth_y = cy + 35
        mouth_width = 40
        
        if self.current_state == VisualState.IDLE:
            # Boca tranquila (línea curva suave)
            painter.setPen(QPen(self.mouth_color, 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            
            mouth_rect = QRectF(cx - mouth_width // 2, mouth_y, mouth_width, 10)
            painter.drawArc(mouth_rect, 0, -16 * 6)  # Sonrisa suave
        
        elif self.current_state == VisualState.LISTENING:
            # Boca ligeramente abierta (escuchando)
            painter.setPen(QPen(QColor(100, 200, 255), 2))
            painter.setBrush(QBrush(QColor(80, 180, 240, 150)))
            
            mouth_rect = QRectF(cx - mouth_width // 2, mouth_y, mouth_width, 15)
            painter.drawEllipse(mouth_rect)
        
        elif self.current_state == VisualState.THINKING:
            # Boca en posición neutral/pensativa
            painter.setPen(QPen(QColor(90, 190, 240), 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            
            mouth_rect = QRectF(cx - mouth_width // 2, mouth_y, mouth_width, 8)
            painter.drawArc(mouth_rect, 0, -8 * 6)  # Línea casi recta
        
        elif self.current_state == VisualState.SPEAKING:
            # Boca animada modulando formas
            modulate = abs((self.animation_frame * 3 % 60) - 30) / 30
            mouth_height = 10 + (15 * modulate)
            
            painter.setPen(QPen(QColor(110, 210, 255), 2))
            painter.setBrush(QBrush(QColor(90, 190, 240, 180)))
            
            mouth_rect = QRectF(
                cx - mouth_width // 2,
                mouth_y - mouth_height // 2,
                mouth_width,
                mouth_height
            )
            painter.drawEllipse(mouth_rect)
    
    def _draw_notification(self, painter: QPainter, cx: int, cy: int) -> None:
        """Dibuja texto de notificación."""
        painter.setPen(QColor(200, 220, 255))
        painter.setFont(QFont("Arial", 10))
        
        text_rect = QRectF(10, self.widget_height - 30, self.widget_width - 20, 25)
        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignCenter,
            self.notification_text
        )
    
    def mousePressEvent(self, event) -> None:
        """Captura el evento de presión del ratón para arrastre."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
    
    def mouseMoveEvent(self, event) -> None:
        """Maneja el movimiento del ratón para arrastre."""
        if event.buttons() == Qt.MouseButton.LeftButton and self.drag_position:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()
    
    def mouseReleaseEvent(self, event) -> None:
        """Libera el arrastre."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = None


def create_floating_widget() -> FloatingWidget:
    """Factory function para crear el widget flotante."""
    return FloatingWidget()


if __name__ == "__main__":
    # Demo standalone
    app = QApplication(sys.argv)
    
    widget = FloatingWidget()
    widget.show()
    
    # Demo de ciclos de estado
    def cycle_states():
        static_vars = cycle_states.__dict__
        if 'state_index' not in static_vars:
            static_vars['state_index'] = 0
        
        states = [VisualState.IDLE, VisualState.LISTENING, 
                  VisualState.THINKING, VisualState.SPEAKING]
        
        widget.set_state(states[static_vars['state_index']])
        static_vars['state_index'] = (static_vars['state_index'] + 1) % len(states)
    
    timer = QTimer()
    timer.timeout.connect(cycle_states)
    timer.start(2000)
    
    sys.exit(app.exec())
