# widgets/api_key_guide_dialog.py

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

class ApiKeyGuideDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gemini APIキーの取得方法")
        self.setMinimumSize(550, 400)
        self.setModal(True)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        title_label = QLabel("Gemini APIキーの取得ガイド")
        title_label.setObjectName("SettingsTitle")
        main_layout.addWidget(title_label)
        
        step1_layout = self._create_step_layout(
            "1. Google AI Studioにアクセス",
            "下のボタンをクリックしてGoogle AI Studioを開き、Googleアカウントでログインします。"
        )
        main_layout.addLayout(step1_layout)

        link_button = QPushButton("Google AI Studioを開く")
        link_button.setObjectName("SaveButton")
        link_button.clicked.connect(self._open_ai_studio)
        main_layout.addWidget(link_button, 0, Qt.AlignmentFlag.AlignCenter)

        step2_layout = self._create_step_layout(
            "2. APIキーを作成",
            "ページ左側にあるメニューから「Get API key」をクリックし、次に表示される「Create API key in new project」ボタンを押します。"
        )
        main_layout.addLayout(step2_layout)

        step3_layout = self._create_step_layout(
            "3. APIキーをコピーして貼り付け",
            "生成されたAPIキーが表示されたら、コピーアイコンをクリックしてコピーします。その後、このキーを設定画面の入力欄に貼り付けてください。"
        )
        main_layout.addLayout(step3_layout)

        main_layout.addStretch()

        button_layout = QHBoxLayout()
        close_button = QPushButton("閉じる")
        close_button.setObjectName("CancelButton")
        close_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        button_layout.addStretch()
        main_layout.addLayout(button_layout)

    def _create_step_layout(self, title, description):
        layout = QVBoxLayout()
        layout.setSpacing(5)

        title_label = QLabel(title)
        title_label.setObjectName("SettingsLabel")
        
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        
        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        
        return layout

    def _open_ai_studio(self):
        url = QUrl("https://aistudio.google.com/app/apikey")
        QDesktopServices.openUrl(url)