# app.py

import sys
import os
from dotenv import load_dotenv
import qtawesome as qta
from markdown import markdown
import multiprocessing
from multiprocessing import Queue
import time
from datetime import datetime
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QLabel, QMessageBox, QFileDialog, QLineEdit,
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFrame, QProgressBar, QApplication,
    QStackedWidget, QListWidgetItem
)
from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QResizeEvent

import requests
import zipfile
import tempfile
from pydub import AudioSegment
import re

import utils
import styles
import cache_manager
from worker import run_worker_process
from widgets.settings_dialog import SettingsDialog
from widgets.side_panel import SidePanel
from widgets.chat_widget import ModernChatWidget
from widgets.welcome_widget import WelcomeWidget
from widgets.about_dialog import AboutDialog
from widgets.history_item_widget import HistoryItemWidget
from file_processor import LIBRARY_MAP
import subprocess

FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"


class StreamingResponseManager:
    """Manages streaming responses uniformly."""
    
    def __init__(self, logger=None):
        self.logger = logger
        self._chunks = []
        self._display_text = ""
        self._is_streaming = False
        
        self.last_update_time = 0
        self.base_update_interval = 100
        self.current_update_interval = self.base_update_interval
        self.max_update_interval = 500
        self.update_threshold = 150
        
        self.updates_performed = 0
        self.updates_skipped = 0
    
    def start_streaming(self):
        self._is_streaming = True
        self._chunks.clear()
        self._display_text = ""
        self.last_update_time = 0
    
    def add_chunk(self, chunk: str):
        if not chunk or not self._is_streaming:
            return
        
        self._chunks.append(chunk)
        
        if len(self._chunks) > 50:
            self._compress_chunks()
    
    def _compress_chunks(self):
        if len(self._chunks) > 1:
            combined = ''.join(self._chunks)
            self._chunks = [combined]
    
    def should_update_display(self) -> bool:
        if not self._chunks:
            self.updates_skipped += 1
            self._adjust_update_interval(False)
            return False
        
        current_time = time.time() * 1000
        time_elapsed = current_time - self.last_update_time
        
        pending_chars = sum(len(chunk) for chunk in self._chunks)
        force_update = pending_chars >= self.update_threshold
        
        should_update = time_elapsed >= self.current_update_interval or force_update
        
        if should_update:
            self.last_update_time = current_time
            self.updates_performed += 1
            self._adjust_update_interval(True)
            return True
        
        self.updates_skipped += 1
        return False
    
    def get_display_text(self, with_cursor=True) -> str:
        if self._chunks:
            new_content = ''.join(self._chunks)
            self._display_text += new_content
            self._chunks.clear()
        
        if with_cursor and self._is_streaming:
            return self._display_text + " |"
        return self._display_text
    
    def finalize(self) -> str:
        self._is_streaming = False
        final_text = self.get_display_text(with_cursor=False)
        
        if self.logger:
            skip_ratio = self.updates_skipped / max(1, self.updates_performed + self.updates_skipped)
            self.logger.info(
                f"Streaming completed: {self.updates_performed} updates, "
                f"{self.updates_skipped} skipped (ratio: {skip_ratio:.2f})"
            )
        
        return final_text
    
    def _adjust_update_interval(self, was_updated: bool):
        if was_updated:
            self.current_update_interval = max(
                self.base_update_interval, 
                int(self.current_update_interval * 0.9)
            )
        else:
            self.current_update_interval = min(
                self.max_update_interval, 
                int(self.current_update_interval * 1.1)
            )
    
    def get_stats(self) -> dict:
        total = self.updates_performed + self.updates_skipped
        return {
            'updates': self.updates_performed,
            'skips': self.updates_skipped,
            'skip_ratio': self.updates_skipped / max(1, total),
            'current_interval': self.current_update_interval,
            'chunks_in_buffer': len(self._chunks),
            'display_text_length': len(self._display_text)
        }


class PerformanceMonitor:
    """Lightweight performance monitoring."""
    
    def __init__(self, logger=None):
        self.logger = logger
        self.memory_readings = []
        self.processing_times = {}
        self.start_time = time.time()
        self.enabled = PSUTIL_AVAILABLE
        
        if not self.enabled and logger:
            logger.warning("psutil not available, performance monitoring disabled")
    
    def record_memory(self) -> Optional[float]:
        if not self.enabled:
            return None
        
        try:
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            self.memory_readings.append({
                'memory_mb': memory_mb,
                'timestamp': time.time() - self.start_time
            })
            return memory_mb
        except Exception:
            return None
    
    def start_timing(self, operation: str):
        self.processing_times[operation] = time.time()
    
    def end_timing(self, operation: str):
        if operation in self.processing_times:
            duration = time.time() - self.processing_times[operation]
            del self.processing_times[operation]
            return duration
        return None
    
    def get_memory_stats(self) -> dict:
        if not self.memory_readings:
            return {'available': False}
        
        memories = [r['memory_mb'] for r in self.memory_readings]
        return {
            'available': True,
            'current_mb': round(memories[-1], 1),
            'average_mb': round(sum(memories) / len(memories), 1),
            'peak_mb': round(max(memories), 1),
            'samples': len(memories)
        }


class OptimizedTextProcessor:
    """Optimized text processing."""
    
    @staticmethod
    def smart_chunk_split(text: str, max_chunk_size: int = 15000) -> list[str]:
        if len(text) <= max_chunk_size:
            return [text]
        
        chunks = []
        pos = 0
        
        while pos < len(text):
            end_pos = min(pos + max_chunk_size, len(text))
            
            if end_pos < len(text):
                boundaries = [
                    ('\n\n', 2),
                    ('。\n', 2),
                    ('。', 1),
                    ('\n', 1),
                    ('、', 1),
                    (' ', 1)
                ]
                
                for delimiter, offset in boundaries:
                    boundary_pos = text.rfind(delimiter, pos, end_pos)
                    if boundary_pos > pos:
                        end_pos = boundary_pos + offset
                        break
            
            chunks.append(text[pos:end_pos])
            pos = end_pos
        
        return chunks
    
    @staticmethod
    def optimize_display_format(text: str) -> tuple[Qt.TextFormat, str]:
        has_markdown = any(pattern in text for pattern in ['**', '##', '- ', '```', '[', ']('])
        
        if len(text) > 8000:
            return Qt.TextFormat.PlainText, text
        elif has_markdown:
            return Qt.TextFormat.RichText, markdown(text)
        else:
            return Qt.TextFormat.PlainText, text


class FfmpegDownloader(QThread):
    progress = Signal(int)
    finished = Signal(str)
    error = Signal(str)
    
    def __init__(self, target_dir):
        super().__init__()
        self.target_dir = target_dir
    
    def run(self):
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp_file:
                self.progress.emit(0)
                response = requests.get(FFMPEG_URL, stream=True)
                response.raise_for_status()
                total_size = int(response.headers.get('content-length', 0))
                downloaded_size = 0
                
                for chunk in response.iter_content(chunk_size=8192):
                    tmp_file.write(chunk)
                    downloaded_size += len(chunk)
                    if total_size > 0:
                        percent = int((downloaded_size / total_size) * 50)
                        self.progress.emit(percent)
                
                tmp_file_path = tmp_file.name
            
            self.progress.emit(50)
            with zipfile.ZipFile(tmp_file_path, 'r') as zip_ref:
                top_level_folder = zip_ref.namelist()[0].split('/')[0]
                zip_ref.extractall(self.target_dir)
            
            os.unlink(tmp_file_path)
            final_path = os.path.join(self.target_dir, top_level_folder)
            self.progress.emit(100)
            self.finished.emit(final_path)
            
        except Exception as e:
            self.error.emit(f"FFmpegのダウンロードまたは展開に失敗しました: {e}")


class GeminiStyleApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.logger = utils.setup_logging()
        
        self.response_manager = StreamingResponseManager(self.logger)
        self.performance_monitor = PerformanceMonitor(self.logger)
        
        self.config = utils.load_config()
        self.current_theme = 'light'
        self.is_streaming = False
        self.ffmpeg_path = None
        self.worker_process = None
        self.queue = None
        self.conversation_history = []
        self.processed_content = None
        self.current_task_is_chat_mode = False
        self.installing_library = None
        self.document_context = None
        self.current_conversation_id = None
        self.current_url = None
        
        self.queue_check_timer = QTimer(self)
        self.queue_check_timer.setInterval(50)
        self.queue_check_timer.timeout.connect(self.check_queue_optimized)
        
        if PSUTIL_AVAILABLE:
            self.perf_timer = QTimer(self)
            self.perf_timer.setInterval(10000)
            self.perf_timer.timeout.connect(self.log_performance_stats)
            self.perf_timer.start()
        
        self.init_ui()
        self.apply_theme()
        
        self.side_panel.history_list_widget.itemClicked.connect(self.on_history_item_clicked)

        self.check_and_install_ffmpeg()
        self.load_api_key_from_env()

        cache_manager.ensure_index_exists()
        
        self.update_history_list()
        self.setAcceptDrops(True)

    def show_about_dialog(self):
        dialog = AboutDialog(self)
        dialog.exec()

    def get_app_data_path(self):
        path = os.path.join(os.getenv('LOCALAPPDATA'), 'LearnWell')
        os.makedirs(path, exist_ok=True)
        return path

    def check_and_install_ffmpeg(self):
        app_data_path = self.get_app_data_path()
        expected_ffmpeg_path = os.path.join(app_data_path, "ffmpeg", "bin", "ffmpeg.exe")
        if os.path.exists(expected_ffmpeg_path):
            self.ffmpeg_path = expected_ffmpeg_path
            AudioSegment.converter = self.ffmpeg_path
            self.logger.info(f"FFmpeg found at: {self.ffmpeg_path}")

            ffprobe_path = os.path.join(os.path.dirname(self.ffmpeg_path), "ffprobe.exe")
            if os.path.exists(ffprobe_path):
                AudioSegment.ffprobe = ffprobe_path
            return
        
        reply = QMessageBox.question(self, "コンポーネントの準備",
            "音声や動画の処理に必要なコンポーネント（FFmpeg）が見つかりませんでした。\n"
            "ダウンロードしてセットアップしますか？（初回のみ）",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.start_ffmpeg_download()
        else:
            self.logger.warning("User declined FFmpeg installation.")
            QMessageBox.warning(self, "機能制限", "FFmpegがセットアップされていないため、音声・動画ファイルの処理はできません。")

    def start_ffmpeg_download(self):
        ffmpeg_base_dir = self.get_app_data_path()
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.new_chat()
        self.stacked_widget.setCurrentWidget(self.chat_container)
        self.ai_response_widget, _ = self.chat_widget.add_ai_message()
        self.ai_response_widget.setPlainText("FFmpegをダウンロード中...")
        self.downloader = FfmpegDownloader(target_dir=ffmpeg_base_dir)
        self.downloader.progress.connect(self.on_ffmpeg_progress)
        self.downloader.finished.connect(self.on_ffmpeg_finished)
        self.downloader.error.connect(self.on_ffmpeg_error)
        self.downloader.start()
        
    def on_ffmpeg_progress(self, value):
        self.progress_bar.setValue(value)

    def on_ffmpeg_finished(self, extracted_folder_path):
        self.progress_bar.setVisible(False)
        final_dir = os.path.join(self.get_app_data_path(), "ffmpeg")
        if os.path.exists(final_dir):
            import shutil
            shutil.rmtree(final_dir)
        os.rename(extracted_folder_path, final_dir)
        self.ffmpeg_path = os.path.join(final_dir, "bin", "ffmpeg.exe")
        AudioSegment.converter = self.ffmpeg_path
        self.logger.info(f"FFmpeg successfully installed at: {self.ffmpeg_path}")
        QMessageBox.information(self, "完了", "FFmpegのセットアップが完了しました。")
        self.new_chat()

    def on_ffmpeg_error(self, message):
        self.progress_bar.setVisible(False)
        self.logger.error(message)
        QMessageBox.critical(self, "エラー", message)
        self.new_chat()

    def init_ui(self):
        self.setWindowTitle("Learnwell")
        self.setGeometry(100, 100, 1400, 900)
        self.setMinimumSize(1200, 700)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        self.side_panel = SidePanel(self)
        content_container = QWidget()
        content_container.setObjectName("ContentContainer")
        content_layout = QVBoxLayout(content_container)
        content_layout.setSpacing(0)
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        self.stacked_widget = QStackedWidget()
        self.welcome_widget = WelcomeWidget()
        self.chat_widget = ModernChatWidget()
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: none;
                border-radius: 4px;
                height: 8px;
                max-height: 8px;
                background-color: #e9ecef;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                border-radius: 4px;
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4dabf7, stop:1 #748ffc);
            }
        """)
        
        self.chat_container = QWidget()
        chat_layout = QVBoxLayout(self.chat_container)
        chat_layout.setContentsMargins(0, 0, 0, 10)
        chat_layout.setSpacing(10)
        chat_layout.addWidget(self.chat_widget, 1)
        chat_layout.addWidget(self.progress_bar)

        self.stacked_widget.addWidget(self.welcome_widget)
        self.stacked_widget.addWidget(self.chat_container)
        
        content_layout.addWidget(self.stacked_widget, 1)
        content_layout.addWidget(self.create_input_area())
        main_layout.addWidget(self.side_panel)
        main_layout.addWidget(content_container, 1)
        
        self.settings_overlay = SettingsDialog(self)
        self.settings_overlay.save_clicked.connect(self.apply_and_hide_settings)
        self.settings_overlay.cancel_clicked.connect(self.hide_settings)
        self.settings_overlay.clear_cache_clicked.connect(self.clear_cache)
        self.settings_overlay.hide()

        self.update_central_widget()

    def create_input_area(self):
        container = QFrame()
        container.setObjectName("InputContainer")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(20, 10, 20, 10)
        
        input_bar = QFrame()
        input_bar.setObjectName("InputBar")
        bar_layout = QHBoxLayout(input_bar)
        bar_layout.setContentsMargins(8, 5, 8, 5)
        
        self.file_button = QPushButton()
        self.file_button.setObjectName("FileButton")
        self.file_button.setFixedSize(36, 36)
        self.file_button.clicked.connect(self.select_file)
        
        self.url_input = QLineEdit()
        self.url_input.setObjectName("UrlInput")
        self.url_input.setPlaceholderText("URLやファイルを入力して要約、またはAIへの質問を入力...")
        self.url_input.returnPressed.connect(self.send_message)
        
        self.send_button = QPushButton()
        self.send_button.setObjectName("SendButton")
        self.send_button.setFixedSize(36, 36)
        self.send_button.setToolTip("送信")
        self.send_button.clicked.connect(self.send_message)
        
        self.stop_button = QPushButton()
        self.stop_button.setObjectName("StopButton")
        self.stop_button.setFixedSize(36, 36)
        self.stop_button.setToolTip("処理を中断")
        self.stop_button.clicked.connect(self.request_stop_worker)
        
        self.input_button_stack = QStackedWidget()
        self.input_button_stack.setFixedSize(36, 36)
        self.input_button_stack.addWidget(self.send_button)
        self.input_button_stack.addWidget(self.stop_button)
        
        bar_layout.addWidget(self.file_button)
        bar_layout.addWidget(self.url_input)
        bar_layout.addWidget(self.input_button_stack)
        
        layout.addWidget(input_bar)
        return container

    def update_central_widget(self):
        if not self.conversation_history:
            self.stacked_widget.setCurrentWidget(self.welcome_widget)
        else:
            self.stacked_widget.setCurrentWidget(self.chat_container)

    def show_settings(self):
        self.settings_overlay.resize(self.size())
        self.settings_overlay.show()
        self.settings_overlay.raise_()

    def hide_settings(self):
        self.settings_overlay.hide()

    def apply_and_hide_settings(self, settings):
        for key, value in settings.items():
            self.config[key] = value
        if settings.get('api_key'):
            self.save_api_key_to_env(settings['api_key'])
        utils.save_config(self.config)
        QMessageBox.information(self, "保存完了", "設定を保存しました。")
        self.hide_settings()

    def new_chat(self):
        if self.is_streaming: 
            return
        self.save_current_conversation()

        self.chat_widget.clear_messages()
        self.url_input.clear()
        self.send_button.setEnabled(True)
        self.conversation_history = []
        self.processed_content = None
        self.document_context = None
        self.file_button.setEnabled(True)
        self.current_conversation_id = None
        self.current_url = None
        
        self.response_manager = StreamingResponseManager(self.logger)
        
        self.update_central_widget()
        self.update_history_list()

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)
        if hasattr(self, 'settings_overlay'):
            self.settings_overlay.resize(self.size())
    
    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "ファイルを選択", "", 
            "All Supported (*.pdf *.png *.jpg *.jpeg *.mp3 *.mp4 *.txt);;All Files (*)"
        )
        if file_path:
            self.url_input.setText(file_path)
            
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls(): 
            event.acceptProposedAction()
            
    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            file_path = event.mimeData().urls()[0].toLocalFile()
            self.url_input.setText(file_path)
            event.acceptProposedAction()
            
    def check_youtube_consent(self, url):
        is_youtube_url = "youtube.com" in url or "youtu.be" in url
        if is_youtube_url and not self.config.get('youtube_consent_given', False):
            reply = QMessageBox.question(self, "機能利用に関する確認",
                "この機能を用いて動画サイトからコンテンツを取得する際は、当該サイトの利用規約および著作権法を遵守する必要があります。\n\n"
                "• コンテンツの著作権は、その制作者または権利者に帰属します。\n"
                "• 違法にアップロードされたコンテンツのダウンロードは法律で禁止されています。\n"
                "• 個人的な学習や研究など、法律で認められた範囲でのみ利用してください。\n\n"
                "上記を理解し、自身の責任において本機能を利用することに同意しますか？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)

            if reply == QMessageBox.StandardButton.Yes:
                self.config['youtube_consent_given'] = True
                utils.save_config(self.config)
                return True
            else:
                return False
        
        return True

    def send_message(self):
        if self.is_streaming: 
            return
        
        self.performance_monitor.start_timing('send_message')
        
        input_text = self.url_input.text().strip()
        if not input_text:
            QMessageBox.warning(self, "入力エラー", "メッセージを入力してください。")
            return

        if not self.check_youtube_consent(input_text):
            self.url_input.setText("処理がキャンセルされました。")
            QTimer.singleShot(5000, lambda: self.url_input.clear())
            return

        if self.stacked_widget.currentWidget() == self.welcome_widget:
            self.stacked_widget.setCurrentWidget(self.chat_container)

        self.is_streaming = True
        self.response_manager.start_streaming()
        self.send_button.setEnabled(False)
        self.input_button_stack.setCurrentWidget(self.stop_button)
        
        api_key = self.config.get('api_key', '')
        
        if not api_key:
            self.show_api_key_dialog()
            self.stop_streaming()
            return

        if not self.conversation_history:
            self.current_conversation_id = cache_manager.save_conversation(
                conversation_id=None,
                history=[],
                processed_content="",
                title=input_text[:30]
            )

        is_url_or_file = (
            re.search(r'https?://[^\s]+', input_text) or
            input_text.lower().startswith('www.') or
            os.path.exists(input_text)
        )

        is_chat_mode = self.processed_content is not None or not is_url_or_file
        self.current_task_is_chat_mode = is_chat_mode
        
        self.chat_widget.add_user_message(input_text)
        self.conversation_history.append({'role': 'user', 'parts': input_text})

        if not is_chat_mode:
            self.processed_content = None
            self.document_context = None
        
        self.ai_response_widget, _ = self.chat_widget.add_ai_message()
        self.url_input.clear()
        
        self.progress_bar.setVisible(True)
        settings = self.prepare_worker_settings(input_text, is_chat_mode)
        if settings:
            self.start_worker(settings)
        else:
            self.on_process_ended()
        
        duration = self.performance_monitor.end_timing('send_message')
        if duration and duration > 0.1:
            self.logger.debug(f"send_message took {duration:.3f}s")

    def stop_streaming(self):
        self.is_streaming = False
        self.send_button.setEnabled(True)
    
    def show_api_key_dialog(self):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("APIキーが必要です")
        msg_box.setText(
            "Learnwellのご利用ありがとうございます！\n\n"
            "このアプリケーションは、あなたご自身のGoogle Gemini APIキーを設定していただくことで、無料でご利用いただけます。"
        )
        msg_box.setInformativeText("下のボタンから設定画面を開き、APIキーを入力してください。")
        
        settings_button = msg_box.addButton("設定画面を開く", QMessageBox.ButtonRole.ActionRole)
        guide_button = msg_box.addButton("取得ガイドを見る", QMessageBox.ButtonRole.ActionRole)
        cancel_button = msg_box.addButton("キャンセル", QMessageBox.ButtonRole.RejectRole)
        
        msg_box.exec()
        
        if msg_box.clickedButton() == settings_button:
            self.show_settings()
        elif msg_box.clickedButton() == guide_button:
            if hasattr(self.settings_overlay, 'show_api_key_guide'):
                self.settings_overlay.show_api_key_guide()
            else:
                QMessageBox.warning(self, "エラー", "APIキーガイド機能が見つかりません。")

    def save_current_conversation(self):
        if self.current_conversation_id and self.conversation_history:
            title = self.conversation_history[0]['parts'][:30]
            if len(self.conversation_history) > 1 and self.conversation_history[1]['role'] == 'model':
                ai_response = self.conversation_history[1]['parts']
                if '「' in ai_response and '」' in ai_response:
                    try:
                        title = ai_response.split('「')[1].split('」')[0]
                    except:
                        pass

            cache_manager.save_conversation(
                conversation_id=self.current_conversation_id,
                history=self.conversation_history,
                processed_content=self.processed_content,
                title=title,
                url=self.current_url
            )

    def prepare_worker_settings(self, input_text, is_chat_mode):
        base_settings = {
            'api_key': self.config.get('api_key'),
            'model': self.config.get('model', 'gemini-1.5-flash-latest'),
            'output_language': self.config.get('output_language', 'Japanese'),
            'whisper_model': self.config.get('whisper_model', 'tiny')
        }
        
        if is_chat_mode:
            base_settings.update({
                'is_chat_mode': True, 
                'chat_history': self.conversation_history, 
                'document_context': self.processed_content
            })
        else:
            if self.processed_content and len(self.processed_content) > 50000:
                chunks = OptimizedTextProcessor.smart_chunk_split(self.processed_content)
                base_settings.update({
                    'is_chat_mode': False, 
                    'video_url': input_text, 
                    'content_text': None,
                    'use_chunk_mode': True,
                    'pre_chunked_content': chunks,
                    'chunk_size': self.config.get('chunk_size', 15000),
                    'max_workers': min(self.config.get('max_workers', 5), len(chunks))
                })
            else:
                base_settings.update({
                    'is_chat_mode': False, 
                    'video_url': input_text, 
                    'content_text': None,
                    'use_chunk_mode': self.config.get('use_chunk_mode', False),
                    'chunk_size': self.config.get('chunk_size', 15000),
                    'max_workers': self.config.get('max_workers', 5)
                })
        
        return base_settings
    
    def start_worker(self, settings):
        self.cleanup_worker()
        self.queue = Queue()
        self.worker_process = multiprocessing.Process(target=run_worker_process, args=(self.queue, settings))
        self.worker_process.start()
        self.queue_check_timer.start()

    def check_queue_optimized(self):
        if not self.queue:
            return
        
        processed = 0
        max_per_cycle = 3
        
        while not self.queue.empty() and processed < max_per_cycle:
            try:
                message_type, payload = self.queue.get_nowait()
                self.handle_worker_message(message_type, payload)
                processed += 1
            except multiprocessing.queues.Empty:
                break
            except Exception as e:
                self.logger.error(f"Queue processing error: {e}")
        
        self.update_streaming_display()
    
    def handle_worker_message(self, message_type: str, payload):
        if message_type == 'progress_percent':
            self.progress_bar.setValue(payload)
        elif message_type == 'partial_result':
            self.response_manager.add_chunk(payload)
        elif message_type == 'finished':
            self.on_task_finished(payload)
        elif message_type == 'error':
            self.on_task_error(payload)
        elif message_type == 'process_finished':
            self.on_process_ended()
        elif message_type == 'status_update':
            self.on_status_update(payload[0], payload[1])
        elif message_type == 'message_box_request':
            self.show_worker_message_box(payload[0], payload[1], payload[2])
        elif message_type == 'install_request':
            self.show_install_dialog_and_install(payload)
    
    def update_streaming_display(self):
        if not hasattr(self, 'ai_response_widget') or not self.ai_response_widget:
            return
        
        if not self.response_manager.should_update_display():
            return
        
        display_text = self.response_manager.get_display_text()
        text_format, formatted_text = OptimizedTextProcessor.optimize_display_format(display_text)
        
        if text_format == Qt.TextFormat.RichText:
            self.ai_response_widget.setHtml(formatted_text)
        else:
            self.ai_response_widget.setPlainText(formatted_text)
        
        self.smart_scroll()
    
    def smart_scroll(self):
        if not hasattr(self, 'chat_widget'):
            return
        
        scrollbar = self.chat_widget.verticalScrollBar()
        if scrollbar.value() >= scrollbar.maximum() - 50:
            QTimer.singleShot(5, lambda: scrollbar.setValue(scrollbar.maximum()))
    
    def log_performance_stats(self):
        memory_stats = self.performance_monitor.get_memory_stats()
        streaming_stats = self.response_manager.get_stats()
        
        if memory_stats['available']:
            self.logger.info(
                f"Performance - Memory: {memory_stats['current_mb']}MB, "
                f"UI Updates: {streaming_stats['updates']}, "
                f"Skip Rate: {streaming_stats['skip_ratio']:.2f}"
            )

    def on_status_update(self, message, is_visible):
        try:
            if is_visible and hasattr(self, 'ai_response_widget'):
                self.ai_response_widget.setPlainText(message)
                self.smart_scroll()
        except Exception as e:
            self.logger.error(f"on_status_updateでのエラー: {e}")
    
    def show_install_dialog_and_install(self, library_name):
        self.is_streaming = False
        self.send_button.setEnabled(True)
        self.cleanup_worker()
        
        library_info = LIBRARY_MAP.get(library_name, {})
        install_command = library_info.get('pip_command')
        friendly_name = library_info.get('friendly_name')
        
        reply = QMessageBox.question(self, "拡張機能のインストール",
            f"{friendly_name} を使用するには、関連ライブラリをインストールする必要があります。\n"
            "インターネット接続が必要です。インストールしますか？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.installing_library = library_name
            self.ai_response_widget.setPlainText(f"「{friendly_name}」をインストール中...")
            QApplication.processEvents()
            
            try:
                subprocess.run([sys.executable, '-m', 'pip', 'install', install_command], check=True)
                self.ai_response_widget.setPlainText(f"「{friendly_name}」のインストールが完了しました。\nもう一度ファイルを開いてください。")
                self.installing_library = None
            except subprocess.CalledProcessError as e:
                self.ai_response_widget.setPlainText(f"⛔ インストール中にエラーが発生しました。\n{e}")
            except Exception as e:
                self.ai_response_widget.setPlainText(f"⛔ インストール中に予期せぬエラーが発生しました。\n{e}")
        else:
            self.ai_response_widget.setPlainText("インストールがキャンセルされました。")

    def show_worker_message_box(self, title, message, msg_type):
        if msg_type == 'warning': 
            QMessageBox.warning(self, title, message)
        else: 
            QMessageBox.critical(self, title, message)
            
    def display_cached_result(self, url, cached_summary, title=""):
        self.chat_widget.add_user_message(url)
        ai_widget, _ = self.chat_widget.add_ai_message()
        display_title = title if title and title != "タイトルなし" else ""
        cached_message = f"✅ **{display_title}**\n\n✅ 履歴から読み込みました。\n\n" + cached_summary
        ai_widget.setHtml(markdown(cached_message))
        self.processed_content = cached_summary
        self.conversation_history.append({'role': 'user', 'parts': url})
        self.conversation_history.append({'role': 'model', 'parts': cached_summary})
        self.file_button.setEnabled(False)
        self.update_central_widget()

    def on_task_finished(self, result):
        if not self.is_streaming:
            return
        
        final_display_text = self.response_manager.finalize()
        
        if self.current_task_is_chat_mode:
            final_text = result
        else:
            final_text, title = "", "要約"
            if isinstance(result, (list, tuple)) and len(result) == 2:
                final_text, title = result
            elif isinstance(result, str):
                final_text = result
            else:
                self.on_task_error(f"予期しない結果形式: {type(result)}")
                return

            self.processed_content = final_text
            self.file_button.setEnabled(False)

        self.conversation_history.append({'role': 'model', 'parts': final_text})
        
        if hasattr(self, 'ai_response_widget'):
            text_format, formatted_text = OptimizedTextProcessor.optimize_display_format(final_text)
            if text_format == Qt.TextFormat.RichText:
                self.ai_response_widget.setHtml(formatted_text)
            else:
                self.ai_response_widget.setPlainText(formatted_text)
        
        self.save_current_conversation()
        self.update_history_list()
            
    def on_task_error(self, error_message):
        error_md = markdown(f"**エラーが発生しました:**\n\n{error_message}")
        if hasattr(self, 'ai_response_widget'):
            self.ai_response_widget.setHtml(error_md)
            
    def request_stop_worker(self):
        """Stops the worker process upon user request."""
        self.logger.info("User requested to stop the worker process.")
        
        self.cleanup_worker()
        
        if hasattr(self, 'ai_response_widget') and self.ai_response_widget:
            final_text = self.response_manager.finalize()
            cancellation_message = final_text + "\n\n---\n🚫 **処理が中断されました。**"
            self.ai_response_widget.setHtml(markdown(cancellation_message))

        self.on_process_ended()

    def on_process_ended(self):
        if self.is_streaming:
            final_text = self.response_manager.finalize()
            if hasattr(self, 'ai_response_widget') and self.ai_response_widget and final_text:
                if final_text.endswith(" |"):
                    final_text = final_text[:-2]
                text_format, formatted_text = OptimizedTextProcessor.optimize_display_format(final_text)
                if text_format == Qt.TextFormat.RichText:
                    self.ai_response_widget.setHtml(formatted_text)
                else:
                    self.ai_response_widget.setPlainText(formatted_text)

        self.is_streaming = False
        self.queue_check_timer.stop()
        self.send_button.setEnabled(True)
        self.input_button_stack.setCurrentWidget(self.send_button)
        self.progress_bar.setVisible(False)
        self.cleanup_worker()
        
        stats = self.response_manager.get_stats()
        self.logger.info(f"Process ended - Streaming stats: {stats}")
        
    def cleanup_worker(self):
        if self.worker_process and self.worker_process.is_alive():
            self.worker_process.terminate()
            self.worker_process.join()
        self.worker_process = None
        
    def update_history_list(self):
        self.side_panel.history_list_widget.clear()
        
        history_items = cache_manager.get_history_list()
        
        for item_info in history_items:
            try:
                dt_obj = datetime.fromisoformat(item_info.get('timestamp'))
                formatted_date = dt_obj.strftime('%Y年%m月%d日 %H:%M')
            except (ValueError, TypeError):
                formatted_date = "日付不明"

            widget = HistoryItemWidget(
                title=item_info.get('title', 'タイトルなし'),
                timestamp=formatted_date,
                snippet=item_info.get('snippet', '')
            )
            
            list_item = QListWidgetItem(self.side_panel.history_list_widget)
            
            list_item.setSizeHint(widget.sizeHint())
            
            list_item.setData(Qt.ItemDataRole.UserRole, item_info)
            
            self.side_panel.history_list_widget.addItem(list_item)
            self.side_panel.history_list_widget.setItemWidget(list_item, widget)

    def on_history_item_clicked(self, item):
        item_info = item.data(Qt.ItemDataRole.UserRole)
        if item_info:
            self.load_history_item(item_info)

    def load_history_item(self, item_info):
        if self.is_streaming: 
            return
        
        self.save_current_conversation()
        self.new_chat()

        item_id = item_info.get('id')
        convo_data = cache_manager.load_conversation(item_id)
        
        if convo_data:
            self.chat_widget.clear_messages()
            self.current_conversation_id = convo_data.get('id')
            self.conversation_history = convo_data.get('history', [])
            self.processed_content = convo_data.get('processed_content')
            self.current_url = convo_data.get('url')

            for message in self.conversation_history:
                if message['role'] == 'user':
                    self.chat_widget.add_user_message(message['parts'])
                elif message['role'] == 'model':
                    ai_widget, _ = self.chat_widget.add_ai_message()
                    text_format, formatted_text = OptimizedTextProcessor.optimize_display_format(message['parts'])
                    if text_format == Qt.TextFormat.RichText:
                        ai_widget.setHtml(formatted_text)
                    else:
                        ai_widget.setPlainText(formatted_text)
            
            if self.processed_content:
                self.file_button.setEnabled(False)
            
            self.update_central_widget()
            
    def clear_cache(self):
        cache_manager.clear_all_cache()
        self.update_history_list()
            
    def apply_theme(self):
        stylesheet = styles.get_stylesheet(self.current_theme)
        self.setStyleSheet(stylesheet)
        icon_color = "#495057"
        self.file_button.setIcon(qta.icon('fa5s.paperclip', color=icon_color))
        self.send_button.setIcon(qta.icon('fa5s.arrow-up', color=icon_color))
        self.stop_button.setIcon(qta.icon('fa5s.stop', color="#c92a2a"))

    def load_api_key_from_env(self):
        dotenv_path = os.path.join(utils.CONFIG_DIR, '.env')
        load_dotenv(dotenv_path=dotenv_path)
        api_key = os.environ.get('GEMINI_API_KEY')
        if api_key: 
            self.config['api_key'] = api_key
            
    def save_api_key_to_env(self, api_key):
        os.makedirs(utils.CONFIG_DIR, exist_ok=True)
        env_path = os.path.join(utils.CONFIG_DIR, '.env')
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(f'GEMINI_API_KEY="{api_key}"\n')
        os.environ['GEMINI_API_KEY'] = api_key
        
    def closeEvent(self, event):
        self.save_current_conversation()
        self.cleanup_worker()
        event.accept()