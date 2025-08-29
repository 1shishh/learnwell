# gemini_api_helper.py

import webbrowser
import pyperclip
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QLabel, QTextEdit, QLineEdit, QMessageBox, QFrame
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont, QPixmap
import requests
import json
import os

class APIKeyValidator(QThread):
    validation_complete = Signal(bool, str)
    
    def __init__(self, api_key):
        super().__init__()
        self.api_key = api_key
    
    def run(self):
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-1.5-flash-latest')
            response = model.generate_content("Hello, this is a test.")
            
            if response.text:
                self.validation_complete.emit(True, "APIキーは有効です！")
            else:
                self.validation_complete.emit(False, "APIキーは無効です。")
        except Exception as e:
            error_msg = str(e)
            if "API key not valid" in error_msg:
                self.validation_complete.emit(False, "APIキーが無効です。正しいキーか確認してください。")
            elif "quota" in error_msg.lower():
                self.validation_complete.emit(True, "APIキーは有効ですが、利用制限に達している可能性があります。")
            else:
                self.validation_complete.emit(False, f"検証エラー: {error_msg[:100]}...")

class GeminiAPIHelper(QWidget):
    """A tool to help users obtain a Gemini API key."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setWindowTitle("Gemini API Key Helper")
        self.setFixedSize(600, 700)
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        title = QLabel("Gemini APIキー取得ガイド")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        step1_frame = self.create_step_frame(
            "ステップ 1: Google AI Studioにアクセス",
            "以下のボタンをクリックして、Google AI Studioのページを開きます。\n"
            "Googleアカウントでログインが必要です。"
        )
        
        open_studio_btn = QPushButton("🌐 Google AI Studioを開く")
        open_studio_btn.clicked.connect(self.open_ai_studio)
        step1_frame.layout().addWidget(open_studio_btn)
        layout.addWidget(step1_frame)
        
        step2_frame = self.create_step_frame(
            "ステップ 2: APIキーを作成",
            "1. 「Get API key」または「APIキーを取得」ボタンをクリック\n"
            "2. 「Create API key」を選択\n"
            "3. プロジェクトを選択（または新規作成）\n"
            "4. 生成されたAPIキーをコピー"
        )
        
        create_key_btn = QPushButton("🔑 APIキー作成ページへ")
        create_key_btn.clicked.connect(self.open_create_key_page)
        step2_frame.layout().addWidget(create_key_btn)
        layout.addWidget(step2_frame)
        
        step3_frame = self.create_step_frame(
            "ステップ 3: APIキーを貼り付けて検証",
            "取得したAPIキーを下のフィールドに貼り付けてください。"
        )
        
        key_layout = QHBoxLayout()
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("AIza... で始まるAPIキーを貼り付け")
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        key_layout.addWidget(self.api_key_input)
        
        paste_btn = QPushButton("📋 貼り付け")
        paste_btn.clicked.connect(self.paste_from_clipboard)
        key_layout.addWidget(paste_btn)
        
        step3_frame.layout().addLayout(key_layout)
        
        validate_btn = QPushButton("✓ APIキーを検証")
        validate_btn.clicked.connect(self.validate_api_key)
        step3_frame.layout().addWidget(validate_btn)
        
        self.result_label = QLabel("")
        self.result_label.setWordWrap(True)
        step3_frame.layout().addWidget(self.result_label)
        
        layout.addWidget(step3_frame)
        
        hints_frame = self.create_step_frame(
            "💡 ヒント",
            "• APIキーは「AIza」で始まる39文字の文字列です\n"
            "• 無料枠: 1分間に60リクエストまで\n"
            "• APIキーは安全に保管し、公開しないでください\n"
            "• 複数のAPIキーを作成して使い分けることも可能です"
        )
        layout.addWidget(hints_frame)

        self.save_btn = QPushButton("💾 APIキーをアプリに設定")
        self.save_btn.clicked.connect(self.save_api_key)
        self.save_btn.setEnabled(False)
        layout.addWidget(self.save_btn)
        
        layout.addStretch()
        
    def create_step_frame(self, title, description):
        """Creates a styled frame for a step."""
        frame = QFrame()
        frame.setFrameStyle(QFrame.Shape.Box)
        frame.setStyleSheet("""
            QFrame {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                background-color: #f8f9fa;
                padding: 10px;
            }
        """)
        
        layout = QVBoxLayout(frame)
        
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #495057;")
        layout.addWidget(desc_label)
        
        return frame
    
    def open_ai_studio(self):
        """Opens Google AI Studio in the default browser."""
        webbrowser.open("https://aistudio.google.com/")
        QMessageBox.information(
            self, 
            "ブラウザを確認", 
            "ブラウザでGoogle AI Studioが開きました。\n"
            "Googleアカウントでログインしてください。"
        )
    
    def open_create_key_page(self):
        """Opens the API key creation page directly."""
        webbrowser.open("https://aistudio.google.com/app/apikey")
        QMessageBox.information(
            self, 
            "ブラウザを確認", 
            "APIキー作成ページが開きました。\n"
            "「Create API key」ボタンをクリックしてキーを生成してください。"
        )
    
    def paste_from_clipboard(self):
        """Pastes text from the clipboard."""
        try:
            clipboard_text = pyperclip.paste()
            if clipboard_text and clipboard_text.startswith("AIza"):
                self.api_key_input.setText(clipboard_text)
                self.result_label.setText("クリップボードからAPIキーを貼り付けました。")
                self.result_label.setStyleSheet("color: #28a745;")
            else:
                self.result_label.setText("クリップボードにAPIキーが見つかりません。")
                self.result_label.setStyleSheet("color: #dc3545;")
        except Exception as e:
            self.result_label.setText(f"貼り付けエラー: {str(e)}")
            self.result_label.setStyleSheet("color: #dc3545;")
    
    def validate_api_key(self):
        """Validates the entered API key."""
        api_key = self.api_key_input.text().strip()
        
        if not api_key:
            self.result_label.setText("APIキーを入力してください。")
            self.result_label.setStyleSheet("color: #dc3545;")
            return
        
        if not api_key.startswith("AIza") or len(api_key) != 39:
            self.result_label.setText(
                "APIキーの形式が正しくありません。\n"
                "「AIza」で始まる39文字の文字列である必要があります。"
            )
            self.result_label.setStyleSheet("color: #dc3545;")
            return
        
        self.result_label.setText("APIキーを検証中...")
        self.result_label.setStyleSheet("color: #007bff;")

        self.validator = APIKeyValidator(api_key)
        self.validator.validation_complete.connect(self.on_validation_complete)
        self.validator.start()
    
    def on_validation_complete(self, is_valid, message):
        """Handles the result of the API key validation."""
        if is_valid:
            self.result_label.setText(f"✅ {message}")
            self.result_label.setStyleSheet("color: #28a745;")
            self.save_btn.setEnabled(True)
        else:
            self.result_label.setText(f"❌ {message}")
            self.result_label.setStyleSheet("color: #dc3545;")
            self.save_btn.setEnabled(False)
    
    def save_api_key(self):
        """Saves the validated API key."""
        api_key = self.api_key_input.text().strip()
        
        if self.parent():
            self.parent().config['api_key'] = api_key
            self.parent().save_api_key_to_env(api_key)
            QMessageBox.information(
                self,
                "設定完了",
                "APIキーがLearnwellアプリに設定されました。\n"
                "このウィンドウを閉じて、アプリをご利用ください。"
            )
            self.close()
        else:
            env_path = os.path.join(os.path.expanduser('~'), '.learnwell_app', '.env')
            os.makedirs(os.path.dirname(env_path), exist_ok=True)
            
            with open(env_path, 'w', encoding='utf-8') as f:
                f.write(f'GEMINI_API_KEY="{api_key}"\n')
            
            QMessageBox.information(
                self,
                "保存完了",
                f"APIキーが保存されました。\n保存先: {env_path}"
            )


def show_api_key_helper(parent_window=None):
    """Shows the API key helper window."""
    helper = GeminiAPIHelper(parent_window)
    helper.show()
    return helper


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    helper = GeminiAPIHelper()
    helper.show()
    sys.exit(app.exec())