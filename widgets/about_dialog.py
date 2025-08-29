# widgets/about_dialog.py

from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices

class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Learnwellについて")
        self.setFixedSize(550, 450)
        self.setModal(True)

        text_browser = QTextBrowser()
        text_browser.setOpenExternalLinks(True)
        text_browser.setHtml(self._get_license_text())

        close_button = QPushButton("閉じる")
        close_button.clicked.connect(self.accept)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        button_layout.addStretch()

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(text_browser)
        main_layout.addLayout(button_layout)

    def _get_license_text(self):

        developer_name = "ish" 

        return f"""
        <html>
        <body style='font-family: "Segoe UI", sans-serif; font-size: 10pt;'>
            <h3 style='margin-bottom: 5px;'>Learnwell - バージョン情報</h3>
            <p>Copyright &copy; 2025 {developer_name}</p>
            <hr>
            
            <h4>■ 本ソフトウェアについて</h4>
            <p>「Learnwell」は、開発者「{developer_name}」が著作権を保有するソフトウェアです。
            ご利用にあたっては、使用許諾契約書（EULA）の条項が適用されます。</p>

            <h4>■ サードパーティライセンス</h4>
            <p>本ソフトウェアは、以下のオープンソースソフトウェアを各ライセンスの条件の下で利用しています。</p>
            
            <ul>
                <li><b>Qt for Python (PySide6)</b>
                    <ul><li>ライセンス: LGPL v3</li>
                        <li><a href="https://www.qt.io/qt-for-python">PySide6公式サイト</a></li>
                    </ul>
                </li>
                <li><b>Google AI Python SDK</b> (Apache License 2.0)</li>
                <li><b>Requests</b> (Apache License 2.0)</li>
                <li><b>Pytesseract</b> (Apache License 2.0)</li>
                <li><b>OpenAI Whisper</b> (MIT License)</li>
                <li><b>Beautiful Soup</b> (MIT License)</li>
                <li><b>pydub</b> (MIT License)</li>
                <li><b>QtAwesome</b> (MIT License)</li>
                <li><b>pypdf</b> (BSD 3-Clause License)</li>
                <li><b>NumPy</b> (BSD 3-Clause License)</li>
                <li><b>Markdown</b> (BSD 3-Clause License)</li>
                <li><b>Pyperclip</b> (BSD 3-Clause License)</li>
                <li><b>python-dotenv</b> (BSD 3-Clause License)</li>
                <li><b>Pillow</b> (HPND License)</li>
                <li><b>yt-dlp</b> (Unlicense / Public Domain)</li>
            </ul>
            <p><i>各ライセンスの全文は、インストールフォルダ内の`licenses`フォルダに同梱されています。</i></p>
        </body>
        </html>
        """