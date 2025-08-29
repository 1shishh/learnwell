# widgets/chat_widget.py

import os
import sys
import pyperclip
from PySide6.QtWidgets import (
    QScrollArea, QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QTextBrowser, QPushButton
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QIcon, QPainter, QBrush, QColor, QPainterPath
from markdown import markdown
import qtawesome as qta


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


class ModernChatWidget(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setObjectName("ContentArea")
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        scroll_content = QWidget()
        self.setWidget(scroll_content)
        
        centering_layout = QHBoxLayout(scroll_content)
        centering_layout.setContentsMargins(20, 20, 20, 20)
        
        self.message_container = QFrame()
        self.message_container.setMaximumWidth(1200)
        
        self.content_layout = QVBoxLayout(self.message_container)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.content_layout.setSpacing(20)
        
        centering_layout.addStretch()
        centering_layout.addWidget(self.message_container)
        centering_layout.addStretch()
        
    def add_user_message(self, text):
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        layout.addStretch() 
        
        content_label = QLabel(text)
        content_label.setObjectName("UserMessageContent")
        content_label.setWordWrap(True)
        content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        
        layout.addWidget(content_label)
        self.content_layout.addWidget(container)
        self.scroll_to_bottom()
        return content_label
        
    def add_ai_message(self):
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)
        
        icon_label = QLabel()
        icon_label.setObjectName("AIIcon")
        icon_label.setFixedSize(32, 32)
        
        canvas = QPixmap(32, 32)
        canvas.fill(Qt.GlobalColor.transparent)

        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QBrush(QColor("#212529")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(0, 0, 0, 0)
        icon_size = 32
        icon_pixmap = QPixmap(resource_path('icon.png'))
        if icon_pixmap.isNull():
            ai_icon = qta.icon('fa5s.robot', color='white')
            icon_pixmap = ai_icon.pixmap(icon_size, icon_size)
        icon_scaled = icon_pixmap.scaled(
            icon_size, icon_size, 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        )
        icon_pos = int((33 - icon_size) / 2)
        painter.drawPixmap(icon_pos, icon_pos, icon_scaled)
        painter.end()
        icon_label.setPixmap(canvas)

        content_browser = QTextBrowser()
        content_browser.setObjectName("AIMessageContent")
        content_browser.setReadOnly(True)
        content_browser.setOpenExternalLinks(True)
        content_browser.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content_browser.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        def update_height():
            content_browser.document().adjustSize()
            height = content_browser.document().size().height()
            content_browser.setMinimumHeight(int(height))

        content_browser.document().contentsChanged.connect(update_height)
        
        content_v_layout_widget = QWidget()
        content_v_layout = QVBoxLayout(content_v_layout_widget)
        content_v_layout.setContentsMargins(0, 0, 0, 0)
        content_v_layout.setSpacing(8)
        content_v_layout.addWidget(content_browser)

        copy_button = QPushButton("  コピー")
        copy_button.setIcon(qta.icon('fa5s.copy', color='#495057'))
        copy_button.setObjectName("SecondaryButton")
        copy_button.setFixedSize(80, 28)
        copy_button.clicked.connect(lambda: self.on_copy_clicked(content_browser, copy_button))

        button_h_layout = QHBoxLayout()
        button_h_layout.addStretch()
        button_h_layout.addWidget(copy_button)
        
        content_v_layout.addLayout(button_h_layout)
        
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(content_v_layout_widget, 1)

        self.content_layout.addWidget(container)
        self.scroll_to_bottom()
        return content_browser, container

    def on_copy_clicked(self, text_browser, button):
        try:
            pyperclip.copy(text_browser.toPlainText())
            original_text = button.text()
            button.setText("  コピー完了!")
            button.setIcon(qta.icon('fa5s.check', color='#28a745'))
            QTimer.singleShot(1500, lambda: (
                button.setText(original_text),
                button.setIcon(qta.icon('fa5s.copy', color='#495057'))
            ))
        except Exception as e:
            print(f"クリップボードへのコピーに失敗しました: {e}")
            original_text = button.text()
            button.setText("  失敗")
            QTimer.singleShot(1500, lambda: button.setText(original_text))
                
    def clear_messages(self):
        while self.content_layout.count():
            child = self.content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
                
    def scroll_to_bottom(self):
        QTimer.singleShot(100, lambda: self.verticalScrollBar().setValue(self.verticalScrollBar().maximum()))