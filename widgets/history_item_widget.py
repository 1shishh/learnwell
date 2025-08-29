# widgets/history_item_widget.py

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent

class HistoryItemWidget(QWidget):
    clicked = Signal()

    def __init__(self, title, timestamp, snippet, parent=None):
        super().__init__(parent)
        self.setObjectName("HistoryItemWidget")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(4)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("HistoryTitle")
        self.title_label.setWordWrap(True)

        snippet_layout = QVBoxLayout()
        snippet_layout.setContentsMargins(0, 5, 0, 0)
        snippet_layout.setSpacing(5)

        self.timestamp_label = QLabel(timestamp)
        self.timestamp_label.setObjectName("HistoryTimestamp")

        self.snippet_label = QLabel(snippet)
        self.snippet_label.setObjectName("HistorySnippet")

        snippet_layout.addWidget(self.timestamp_label)
        snippet_layout.addWidget(self.snippet_label)

        main_layout.addWidget(self.title_label)
        main_layout.addLayout(snippet_layout)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event: QMouseEvent):
        """Emits a signal when the widget is clicked."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)