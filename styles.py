# styles.py

def get_stylesheet(theme_name='light'):
    return """
        /* --- General & Base Styles --- */
        * {
            border: none;
            outline: 0;
            font-family: "Segoe UI", "Helvetica Neue", "Noto Sans", sans-serif;
        }
        
        QMainWindow { 
            background-color: #f8f9fa; 
        }
        
        QWidget#ContentContainer, QScrollArea#ContentArea, QWidget#scrollAreaWidgetContents {
            background-color: #f8f9fa;
        }

        QLabel { 
            color: #212529; 
            font-size: 10pt;
        }
        QCheckBox { color: #495057; }
        QFrame { background-color: transparent; }

        /* --- Loading Animation --- */
        QLabel#LoadingLabel {
            color: #6c757d;
            font-size: 10pt;
            font-style: italic;
            padding-left: 10px;
        }

        /* --- Side Panel --- */
        QFrame#SidePanel { 
            background-color: #ffffff; 
            border-right: 1px solid #dee2e6;
        }
        QFrame#SidePanelHeader {
             border-bottom: 1px solid #dee2e6;
        }
        QLabel#AppNameLabel {
            font-size: 14px;
            font-weight: bold;
            color: #212529;
            padding-left: 5px;
        }
        QPushButton#MenuIcon {
            background-color: transparent;
            border-radius: 6px;
        }
        QPushButton#MenuIcon:hover { background-color: #f1f3f5; }
        
        QPushButton#NewChatButton {
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            color: #343a40;
            border-radius: 8px;
            padding: 10px;
            text-align: left;
            font-weight: 500;
        }
        QPushButton#NewChatButton:hover { background-color: #e9ecef; }
        
        QPushButton#CacheItem {
            background-color: transparent;
            color: #495057;
            border-radius: 6px;
            padding: 9px 10px;
            text-align: left;
        }
        QPushButton#CacheItem:hover { background-color: #f1f3f5; }

        QFrame#BottomControlFrame {
            background-color: transparent;
            border-top: 1px solid #e9ecef;
            padding-top: 5px;
            margin-top: 5px;
        }

        /* --- Main Content --- */
        QLabel#UserMessageContent { 
            font-size: 10pt; 
            background-color: #e9ecef;
            color: #212529;
            padding: 12px 15px; 
            border-radius: 18px;
            border-top-right-radius: 4px;
        }
        
        QTextBrowser#AIMessageContent { 
            font-size: 10pt; 
            color: #343a40; 
            background-color: transparent;
            border: none;
        }
        
        /* --- Bottom Input Bar --- */
        QFrame#InputContainer {
            background-color: #f8f9fa;
            border-top: none; 
        }
        QFrame#InputBar { 
            background-color: #ffffff; 
            border: 1px solid #ced4da;
            border-radius: 24px;
            min-height: 48px;
            max-width: 800px; 
            margin: 0 auto;
        }
        QLineEdit#UrlInput { 
            background-color: transparent; 
            border: none; 
            font-size: 10pt;
            color: #212529; 
            padding-left: 15px; 
        }
        
        /* --- Buttons --- */
        QPushButton#SendButton, QPushButton#FileButton, QPushButton#SettingsButton {
            background-color: transparent;
            border-radius: 18px;
        }
        QPushButton#SendButton:hover:!disabled, QPushButton#FileButton:hover, QPushButton#SettingsButton:hover {
            background-color: #e9ecef;
        }

        QPushButton#StopButton {
            background-color: transparent;
            border-radius: 18px;
        }
        QPushButton#StopButton:hover {
            background-color: #fff5f5;
        }
        
        /* --- Settings Dialog --- */
        QFrame#SettingsContent {
            background-color: #ffffff;
            border: 1px solid #dee2e6;
            border-radius: 12px;
        }
        QLabel#SettingsTitle {
            font-size: 18px;
            font-weight: bold;
            color: #212529;
        }
        QLabel#SettingsLabel { 
            font-weight: bold; 
            color: #495057; 
        }
        QLineEdit#SettingsInput, QTextEdit, QSpinBox#SettingsSpinBox, QComboBox#SettingsCombo {
            background-color: #f8f9fa; 
            border: 1px solid #ced4da; 
            border-radius: 8px; 
            padding: 5px 10px; 
            color: #212529;
            min-height: 22px;
        }
        QLineEdit#SettingsInput:focus, QTextEdit:focus, QSpinBox#SettingsSpinBox:focus, QComboBox#SettingsCombo:focus {
            border: 1px solid #495057;
        }
        
        QComboBox#SettingsCombo::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 25px;
            border-left-width: 1px;
            border-left-color: #ced4da;
            border-left-style: solid;
            border-top-right-radius: 8px;
            border-bottom-right-radius: 8px;
            background-color: transparent;
        }
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            border: 1px solid #ced4da;
            selection-background-color: #e9ecef;
            selection-color: #212529;
            outline: 0px;
        }
        QSpinBox#SettingsSpinBox::up-button, QSpinBox#SettingsSpinBox::down-button {
            subcontrol-origin: border;
            background-color: transparent;
            width: 25px;
            border-left-width: 1px;
            border-left-color: #ced4da;
            border-left-style: solid;
        }
        QSpinBox#SettingsSpinBox::up-button {
            border-top-right-radius: 8px;
        }
        QSpinBox#SettingsSpinBox::down-button {
            border-bottom-right-radius: 8px;
        }
        QSpinBox#SettingsSpinBox::up-button:hover, QSpinBox#SettingsSpinBox::down-button:hover {
            background-color: #e9ecef;
        }
        
        QCheckBox#SettingsCheckBox {
            color: #495057;
            font-size: 10pt;
        }
        QCheckBox#SettingsCheckBox::indicator {
            width: 18px;
            height: 18px;
        }
        QCheckBox#SettingsCheckBox::indicator:unchecked {
            border: 2px solid #ced4da;
            border-radius: 4px;
            background-color: #ffffff;
        }
        QCheckBox#SettingsCheckBox::indicator:checked {
            border: 2px solid #495057;
            border-radius: 4px;
            background-color: #495057;
        }
        QPushButton#SaveButton { 
            background-color: #212529; 
            color: #ffffff; 
            border-radius: 6px; 
            padding: 10px 20px; 
            font-weight: bold; 
        }
        QPushButton#SaveButton:hover { 
            background-color: #343a40; 
        }
        QPushButton#CancelButton, QPushButton#SecondaryButton { 
            background-color: #e9ecef; 
            color: #343a40; 
            border-radius: 6px; 
            padding: 8px 12px; 
            font-weight: bold; 
        }
        QPushButton#CancelButton:hover, QPushButton#SecondaryButton:hover { 
            background-color: #dee2e6; 
        }
        QPushButton#DangerButton { 
            background-color: #f8f9fa; 
            color: #dc3545; 
            border: 1px solid #e9ecef; 
            border-radius: 6px; 
            padding: 10px 20px; 
            font-weight: bold; 
        }
        QPushButton#DangerButton:hover { 
            background-color: #f1f3f5; 
            border-color: #dee2e6; 
        }
        
        /* --- Tab Widget --- */
        QTabWidget::pane { border: none; }
        QTabBar::tab { 
            padding: 10px 15px; 
            color: #6c757d; 
            border-bottom: 2px solid transparent; 
        }
        QTabBar::tab:selected { 
            color: #212529; 
            border-bottom: 2px solid #212529; 
        }
        QTabBar::tab:hover { color: #212529; }

        /* --- Progress Bar --- */
        QProgressBar {
            border: none;
            background-color: #e9ecef;
            border-radius: 2px;
            text-align: center;
            height: 4px;
        }
        QProgressBar::chunk {
            background-color: #495057;
            border-radius: 2px;
        }

        /* --- Scroll Bar --- */
        QScrollBar:vertical {
            border: none;
            background-color: #f8f9fa;
            width: 8px;
            border-radius: 4px;
        }
        QScrollBar::handle:vertical {
            background-color: #ced4da;
            border-radius: 4px;
            min-height: 20px;
        }
        QScrollBar::handle:vertical:hover { background-color: #adb5bd; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            border: none;
            background: none;
        }
        QScrollBar:horizontal {
            border: none;
            background-color: #f8f9fa;
            height: 8px;
            border-radius: 4px;
        }
        QScrollBar::handle:horizontal {
            background-color: #ced4da;
            border-radius: 4px;
            min-width: 20px;
        }
        QScrollBar::handle:horizontal:hover { background-color: #adb5bd; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            border: none;
            background: none;
        }

        /* --- Message Box --- */
        QMessageBox {
            background-color: #ffffff;
            color: #212529;
        }
        QMessageBox QPushButton {
            background-color: #e9ecef;
            color: #343a40;
            border: 1px solid #ced4da;
            border-radius: 6px;
            padding: 8px 16px;
            font-weight: 500;
            min-width: 80px;
        }
        QMessageBox QPushButton:hover { background-color: #dee2e6; }
        QMessageBox QPushButton:default {
            background-color: #495057;
            color: #ffffff;
        }
        QMessageBox QPushButton:default:hover { background-color: #343a40; }

        /* --- Welcome Screen --- */
        QWidget#WelcomeWidget { background-color: transparent; }
        QLabel#WelcomeSubtitle {
            font-size: 11pt;
            color: #6c757d;
        }

        /* --- Side Panel History Item --- */
        QWidget#HistoryItemWidget {
            background-color: transparent;
            border-radius: 6px;
            border: 1px solid transparent;
        }
        QWidget#HistoryItemWidget:hover {
            background-color: #f1f3f5;
            border: 1px solid #dee2e6;
        }
        QLabel#HistoryTitle {
            font-size: 10pt;
            font-weight: 500;
            color: #343a40;
        }
        QLabel#HistoryTimestamp {
            font-size: 8pt;
            color: #868e96;
        }
        QLabel#HistorySnippet {
            font-size: 9pt;
            color: #495057;
        }
    """