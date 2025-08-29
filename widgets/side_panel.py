from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox,
    QListWidget, QListWidgetItem, QWidget
)
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve
from datetime import datetime

import qtawesome as qta
from widgets.history_item_widget import HistoryItemWidget

class SidePanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SidePanel")
        self.EXPANDED_WIDTH = 320
        self.COLLAPSED_WIDTH = 55
        self.is_expanded = False
        self.is_pinned = False

        self.setFixedWidth(self.COLLAPSED_WIDTH)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        header_frame = QFrame()
        header_frame.setObjectName("SidePanelHeader")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(12, 10, 10, 10)

        self.menu_icon = QPushButton()
        self.menu_icon.setObjectName("MenuIcon")
        self.menu_icon.setFixedSize(30, 30)
        self.menu_icon.clicked.connect(self.toggle_pinned_state)

        self.app_label = QLabel("Learnwell")
        self.app_label.setObjectName("AppNameLabel")
        self.app_label.hide()

        header_layout.addWidget(self.menu_icon)
        header_layout.addWidget(self.app_label)
        header_layout.addStretch()

        main_layout.addWidget(header_frame)

        self.content_widget = QWidget()
        self.content_widget.hide()
        content_layout = QVBoxLayout(self.content_widget)
        content_layout.setContentsMargins(10, 10, 10, 10)
        content_layout.setSpacing(10)

        self.new_chat_button = QPushButton("  新しいチャット")
        self.new_chat_button.setObjectName("NewChatButton")
        self.new_chat_button.setIcon(qta.icon('fa5s.plus', color='#343a40'))
        self.new_chat_button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.new_chat_button.clicked.connect(self.parent().new_chat)
        content_layout.addWidget(self.new_chat_button)

        self.history_list_widget = QListWidget()
        self.history_list_widget.setObjectName("HistoryList")
        self.history_list_widget.setStyleSheet("""
            QListWidget#HistoryList {
                border: none;
                background-color: transparent;
            }
            QListWidget::item {
                border-radius: 6px;
                margin-bottom: 4px;
            }
            QListWidget::item:hover {
                background-color: #f1f3f5;
            }
            QListWidget::item:selected {
                background-color: #e9ecef;
            }
        """)
        
        content_layout.addWidget(self.history_list_widget, 1)

        bottom_control_frame = QFrame()
        bottom_control_frame.setObjectName("BottomControlFrame")
        bottom_control_layout = QVBoxLayout(bottom_control_frame)
        bottom_control_layout.setContentsMargins(5, 5, 5, 5)

        self.ignore_cache_checkbox = QCheckBox("キャッシュを無視")
        bottom_control_layout.addWidget(self.ignore_cache_checkbox)

        content_layout.addWidget(bottom_control_frame)
        main_layout.addWidget(self.content_widget, 1)

        main_layout.addStretch()

        bottom_frame = QFrame()
        bottom_layout = QHBoxLayout(bottom_frame)
        bottom_layout.setContentsMargins(10, 10, 10, 10)
        
        icon_color = "#495057"
        
        self.settings_button = QPushButton()
        self.settings_button.setObjectName("SettingsButton")
        self.settings_button.setFixedSize(40, 40)
        self.settings_button.setToolTip("設定")
        self.settings_button.clicked.connect(self.parent().show_settings)
        self.settings_button.setIcon(qta.icon('fa5s.cog', color=icon_color))
        
        self.about_button = QPushButton(" このアプリについて")
        self.about_button.setObjectName("CacheItem")
        self.about_button.setToolTip("このアプリについて")
        self.about_button.clicked.connect(self.parent().show_about_dialog)
        self.about_button.setIcon(qta.icon('fa5s.info-circle', color=icon_color))
        self.about_button.hide()
        
        bottom_layout.addWidget(self.settings_button)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.about_button)
        
        main_layout.addWidget(bottom_frame)
        
        self.menu_icon.setText("")
        self.menu_icon.setIcon(qta.icon('fa5s.bars', color=icon_color))

        self.expand_animation = QPropertyAnimation(self, b"minimumWidth")
        self.expand_animation.setDuration(200)
        self.expand_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def toggle_pinned_state(self):
        if self.is_pinned:
            self.is_pinned = False
            self.collapse()
        else:
            self.is_pinned = True
            self.expand()

    def expand(self):
        if not self.is_expanded:
            self.is_expanded = True
            self.expand_animation.setStartValue(self.width())
            self.expand_animation.setEndValue(self.EXPANDED_WIDTH)
            self.expand_animation.start()
            self.app_label.show()
            self.content_widget.show()
            self.about_button.show()

    def collapse(self):
        if self.is_expanded:
            self.is_expanded = False
            self.is_pinned = False
            self.expand_animation.setStartValue(self.width())
            self.expand_animation.setEndValue(self.COLLAPSED_WIDTH)
            self.expand_animation.start()
            self.app_label.hide()
            self.content_widget.hide()
            self.about_button.hide()

    def enterEvent(self, event):
        if not self.is_pinned:
            self.expand()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if not self.is_pinned:
            self.collapse()
        super().leaveEvent(event)