# widgets/welcome_widget.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt, QVariantAnimation
from PySide6.QtGui import QPainter, QLinearGradient, QFont, QColor, QBrush, QPen

class GradientLabel(QLabel):
    """
    QPainterとQVariantAnimationを使ってテキストのグラデーションを
    アニメーションさせるカスタムQLabel。
    """
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._start_color = QColor(138, 43, 226)
        self._end_color = QColor(65, 105, 225)  

        self.start_color_anim = QVariantAnimation(self)
        self.start_color_anim.setDuration(4000)  #4s
        self.start_color_anim.setLoopCount(-1)   #el
        self.start_color_anim.setKeyValueAt(0.0, QColor(138, 43, 226)) 
        self.start_color_anim.setKeyValueAt(0.5, QColor(255, 20, 147))
        self.start_color_anim.setKeyValueAt(1.0, QColor(138, 43, 226)) 
        self.start_color_anim.valueChanged.connect(self._set_start_color)

        self.end_color_anim = QVariantAnimation(self)
        self.end_color_anim.setDuration(4000)
        self.end_color_anim.setLoopCount(-1)
        self.end_color_anim.setKeyValueAt(0.0, QColor(65, 105, 225))
        self.end_color_anim.setKeyValueAt(0.5, QColor(0, 191, 255))
        self.end_color_anim.setKeyValueAt(1.0, QColor(65, 105, 225))
        self.end_color_anim.valueChanged.connect(self._set_end_color)

        self.start_color_anim.start()
        self.end_color_anim.start()

    def _set_start_color(self, color: QColor):
        """アニメーションから新しい開始色を受け取り、再描画を要求するスロット"""
        self._start_color = color
        self.update() 

    def _set_end_color(self, color: QColor):
        """アニメーションから新しい終了色を受け取るスロット"""
        self._end_color = color

    def paintEvent(self, event):
        """ウィジェットの描画イベント"""
        if not self.text():
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0.0, self._start_color)
        gradient.setColorAt(1.0, self._end_color)

        brush = QBrush(gradient)
        pen = QPen()
        pen.setBrush(brush)
        painter.setPen(pen)

        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        painter.setFont(font)

        painter.drawText(self.rect(), self.alignment(), self.text())

class WelcomeWidget(QWidget):
    """
    チャット履歴がない場合に表示されるウェルカム画面ウィジェット。
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("WelcomeWidget")
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.setSpacing(15)

        title_label = GradientLabel("Welcome to Learnwell")
        title_label.setObjectName("WelcomeTitle")

        subtitle_label = QLabel("画面下の入力バーから、AIへの質問を始めてみましょう。")
        subtitle_label.setObjectName("WelcomeSubtitle")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addStretch()
        main_layout.addWidget(title_label)
        main_layout.addWidget(subtitle_label)
        main_layout.addStretch()