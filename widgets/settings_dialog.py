# widgets/settings_dialog.py

from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QLineEdit, QComboBox,
    QCheckBox, QSpinBox, QVBoxLayout, QHBoxLayout, QTextEdit,
    QFrame, QScrollArea, QTabWidget, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent

from config import LANGUAGES
import cache_manager
from widgets.api_key_guide_dialog import ApiKeyGuideDialog

class SettingsDialog(QWidget):
    save_clicked = Signal(dict)
    cancel_clicked = Signal()
    clear_cache_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_overlay()
        self.setup_content()
        self.apply_styles()

    def setup_overlay(self):
        if self.parent():
            self.resize(self.parent().size())
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(50, 50, 50, 50)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.content_frame = QFrame()
        self.content_frame.setFixedSize(600, 700)
        self.content_frame.setObjectName("SettingsContent")
        
        main_layout.addWidget(self.content_frame)

    def setup_content(self):
        content_layout = QVBoxLayout(self.content_frame)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(20)
        
        title_label = QLabel("設定")
        title_label.setObjectName("SettingsTitle")
        content_layout.addWidget(title_label)
        
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_general_settings_tab(), "一般設定")
        self.tabs.addTab(self.create_cache_settings_tab(), "キャッシュ管理")
        
        content_layout.addWidget(self.tabs)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.cancel_button = QPushButton("キャンセル")
        self.cancel_button.setObjectName("CancelButton")
        self.cancel_button.clicked.connect(self.cancel_clicked.emit)
        
        self.save_button = QPushButton("保存")
        self.save_button.setObjectName("SaveButton")
        self.save_button.clicked.connect(self.on_save)
        
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.save_button)
        
        content_layout.addLayout(button_layout)

    def create_general_settings_tab(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(25)
        layout.setContentsMargins(10, 20, 10, 10)
        
        api_section = QVBoxLayout()
        api_label = QLabel("API Key")
        api_label.setObjectName("SettingsLabel")
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("Gemini API Keyを入力...")
        self.api_key_input.setObjectName("SettingsInput")
        
        api_input_layout = QHBoxLayout()
        api_input_layout.addWidget(self.api_key_input, 1)
        self.guide_button = QPushButton("？ 取得ガイド")
        self.guide_button.setToolTip("APIキーの取得方法ガイドを開きます")
        self.guide_button.setObjectName("SecondaryButton")
        self.guide_button.clicked.connect(self.show_api_key_guide)
        api_input_layout.addWidget(self.guide_button)

        api_section.addWidget(api_label)
        api_section.addLayout(api_input_layout)
        layout.addLayout(api_section)
        
        model_section = QVBoxLayout()
        model_label = QLabel("AIモデル")
        model_label.setObjectName("SettingsLabel")
        self.model_combo = QComboBox()
        self.model_combo.addItems(['gemini-1.5-pro-latest', 'gemini-1.5-flash-latest', 'gemini-1.0-pro'])
        self.model_combo.setObjectName("SettingsCombo")
        model_section.addWidget(model_label)
        model_section.addWidget(self.model_combo)
        layout.addLayout(model_section)
        
        output_section = QVBoxLayout()
        output_label = QLabel("出力言語")
        output_label.setObjectName("SettingsLabel")
        self.output_language_combo = QComboBox()
        self.output_language_combo.addItems(LANGUAGES.keys())
        self.output_language_combo.setObjectName("SettingsCombo")
        output_section.addWidget(output_label)
        output_section.addWidget(self.output_language_combo)
        layout.addLayout(output_section)
        
        chunk_section = QVBoxLayout()
        self.chunk_mode_checkbox = QCheckBox("長時間コンテンツモードを有効にする")
        self.chunk_mode_checkbox.setObjectName("SettingsCheckBox")
        chunk_section.addWidget(self.chunk_mode_checkbox)
        
        chunk_size_section = QHBoxLayout()
        self.chunk_size_label = QLabel("分割サイズ:")
        self.chunk_size_label.setObjectName("SettingsLabel")
        self.chunk_size_spinbox = QSpinBox()
        self.chunk_size_spinbox.setRange(1000, 50000)
        self.chunk_size_spinbox.setValue(15000)
        self.chunk_size_spinbox.setSuffix(" 文字")
        self.chunk_size_spinbox.setObjectName("SettingsSpinBox")
        
        chunk_size_section.addWidget(self.chunk_size_label)
        chunk_size_section.addWidget(self.chunk_size_spinbox)
        chunk_size_section.addStretch()
        
        chunk_section.addLayout(chunk_size_section)
        layout.addLayout(chunk_section)
        
        self.chunk_mode_checkbox.toggled.connect(self.chunk_size_label.setEnabled)
        self.chunk_mode_checkbox.toggled.connect(self.chunk_size_spinbox.setEnabled)
        
        whisper_section = QVBoxLayout()
        whisper_label = QLabel("音声認識モデル")
        whisper_label.setObjectName("SettingsLabel")
        self.whisper_model_combo = QComboBox()
        self.whisper_model_combo.addItems([
            'tiny (最高速・標準精度)', 
            'base (高速・良い精度)', 
            'small (普通・高精度)', 
            'medium (低速・最高精度)'
        ])
        self.whisper_model_combo.setObjectName("SettingsCombo")
        whisper_section.addWidget(whisper_label)
        whisper_section.addWidget(self.whisper_model_combo)
        layout.addLayout(whisper_section)
        
        layout.addStretch()
        return container

    def create_cache_settings_tab(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(20)
        layout.setContentsMargins(10, 20, 10, 10)

        self.cache_info_label = QLabel("ここにキャッシュ情報が表示されます。")
        self.cache_info_label.setObjectName("SettingsLabel")
        self.cache_info_label.setWordWrap(True)

        self.clear_cache_button = QPushButton("全てのキャッシュを削除")
        self.clear_cache_button.setObjectName("DangerButton")
        self.clear_cache_button.clicked.connect(self.on_clear_cache_clicked)

        layout.addWidget(self.cache_info_label)
        layout.addWidget(self.clear_cache_button)
        layout.addStretch()

        return container
        
    def on_clear_cache_clicked(self):
        reply = QMessageBox.question(self, "確認", 
                                     "本当にすべてのキャッシュを削除しますか？\nこの操作は元に戻せません。",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.clear_cache_clicked.emit()
            QMessageBox.information(self, "完了", "キャッシュを削除しました。")
            self.update_cache_info()

    def update_cache_info(self):
        info = cache_manager.get_cache_info()
        count = info.get('count', 0)
        size_mb = info.get('total_size', 0) / (1024 * 1024)
        
        self.cache_info_label.setText(
            f"キャッシュ済みアイテム数: {count}件\n"
            f"合計サイズ: {size_mb:.2f} MB"
        )

    def apply_styles(self):
        pass

    def get_settings(self):
        settings = {
            'api_key': self.api_key_input.text(),
            'model': self.model_combo.currentText(),
            'output_language': self.output_language_combo.currentText(),
            'use_chunk_mode': self.chunk_mode_checkbox.isChecked(),
            'chunk_size': self.chunk_size_spinbox.value(),
            'whisper_model': self.whisper_model_combo.currentText().split(' ')[0],
        }
        return settings

    def show(self):
        self.api_key_input.setText(self.parent().config.get('api_key', ''))
        self.model_combo.setCurrentText(self.parent().config.get('model', 'gemini-1.5-flash-latest'))
        self.output_language_combo.setCurrentText(self.parent().config.get('output_language', 'Japanese'))
        use_chunk_mode = self.parent().config.get('use_chunk_mode', False)
        self.chunk_mode_checkbox.setChecked(use_chunk_mode)
        self.chunk_size_spinbox.setValue(self.parent().config.get('chunk_size', 15000))
        self.chunk_size_label.setEnabled(use_chunk_mode)
        self.chunk_size_spinbox.setEnabled(use_chunk_mode)

        whisper_model_name = self.parent().config.get('whisper_model', 'tiny')
        index = self.whisper_model_combo.findText(f"{whisper_model_name} (", Qt.MatchFlag.MatchStartsWith)
        if index != -1:
            self.whisper_model_combo.setCurrentIndex(index)
        
        self.update_cache_info()
        super().show()

    def on_save(self):
        settings = self.get_settings()
        self.save_clicked.emit(settings)

    def mousePressEvent(self, event: QMouseEvent):
        if not self.content_frame.geometry().contains(event.pos()):
            self.cancel_clicked.emit()
            event.accept()
        else:
            event.ignore()

    def resizeEvent(self, event):
        if self.parent():
            self.resize(self.parent().size())
        super().resizeEvent(event)

    def show_api_key_guide(self):
        guide_dialog = ApiKeyGuideDialog(self)
        guide_dialog.exec()