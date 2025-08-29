import sys
import os
import ctypes
import multiprocessing

os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QFont

from app import GeminiStyleApp

def main():
    myappid = 'ish.learnwell.gemini.v1'
    if sys.platform == 'win32':
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)

    app = QApplication(sys.argv)

    if sys.platform == 'win32':
        font = QFont("Segoe UI", 9)
    elif sys.platform == 'darwin':
        font = QFont("Helvetica Neue", 10)
    else:
        font = QFont("Noto Sans", 9)
    app.setFont(font)

    icon_path = 'icon.png'
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    main_window = GeminiStyleApp()
    main_window.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()