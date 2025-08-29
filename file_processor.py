# file_processor.py

import os
import mimetypes
import tempfile
import requests

from pypdf import PdfReader

class LibraryNotAvailableError(Exception):
    pass

class FileProcessingError(Exception):
    pass

LIBRARY_MAP = {
    "pypdf": {"friendly_name": "PDF解析機能", "pip_command": "pypdf"},
    "pytesseract": {"friendly_name": "画像テキスト認識（OCR）機能", "pip_command": "pytesseract Pillow"},
    "pydub": {"friendly_name": "音声認識機能", "pip_command": "pydub"},
    "whisper": {"friendly_name": "音声認識（Whisper）機能", "pip_command": "faster-whisper"},
    "yt-dlp": {"friendly_name": "YouTube動画文字起こし機能", "pip_command": "yt-dlp"}
}

def _is_pdf_available():
    try:
        import pypdf
        return True
    except ImportError:
        return False

def _is_ocr_available():
    try:
        from PIL import Image
        import pytesseract
        return True
    except ImportError:
        return False

def _is_audio_available():
    try:
        from pydub import AudioSegment
        from faster_whisper import WhisperModel
        return True
    except (ImportError, OSError):
        return False

PDF_AVAILABLE = _is_pdf_available()
OCR_AVAILABLE = _is_ocr_available()
AUDIO_AVAILABLE = _is_audio_available()

def process_file(logger, file_path, queue):
    if not file_path:
        if logger: logger.error("ファイルパスが指定されていません")
        return "（ファイルパスが指定されていません）"
        
    if not os.path.exists(file_path):
        if logger: logger.error(f"ファイルが見つかりません: {file_path}")
        return "（ファイルが見つかりませんでした）"
        
    mime_type, _ = mimetypes.guess_type(file_path)
    
    try:
        result = None
        
        if mime_type == 'application/pdf' or file_path.lower().endswith('.pdf'):
            if not PDF_AVAILABLE:
                raise LibraryNotAvailableError("pypdf")
            result = process_pdf(logger, file_path)
        elif mime_type and mime_type.startswith('image/'):
            if not OCR_AVAILABLE:
                raise LibraryNotAvailableError("pytesseract")
            result = process_image(logger, file_path)
        elif mime_type and mime_type.startswith('text/'):
            result = process_text_file(logger, file_path)
        elif mime_type and mime_type.startswith(('audio/', 'video/')):
            if not AUDIO_AVAILABLE:
                raise LibraryNotAvailableError("pydub")
            result = process_media(logger, file_path)
        else:
            ext = os.path.splitext(file_path.lower())[1]
            if ext in ['.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml']:
                result = process_text_file(logger, file_path)
            elif ext in ['.mp3', '.wav', '.m4a', '.flac', '.mp4', '.avi', '.mov']:
                if not AUDIO_AVAILABLE:
                    raise LibraryNotAvailableError("pydub")
                result = process_media(logger, file_path)
            else:
                raise FileProcessingError(f"このファイル形式 ({mime_type or '不明'}) はサポートされていません。")

        if result is None:
            if logger: logger.warning(f"ファイル処理の結果がNoneになりました: {file_path}")
            return "（ファイルの処理に失敗しました）"
            
        return result
                
    except (LibraryNotAvailableError, FileProcessingError):
        raise
    except Exception as e:
        if logger: logger.error(f"ファイル処理エラー: {e}")
        raise FileProcessingError(f"ファイルの処理中に予期せぬエラーが発生しました:\n{str(e)}")

def process_text_file(logger, file_path):
    """Reads a text file."""
    try:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            encodings = ['shift_jis', 'euc-jp', 'iso-2022-jp', 'cp932']
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        if logger: logger.info(f"エンコーディング {encoding} でファイルを読み込みました")
                        return f.read()
                except UnicodeDecodeError:
                    continue
            if logger: logger.error("サポートされているエンコーディングでファイルを読み込めませんでした")
            return "（テキストファイルの読み込みに失敗しました）"
    except Exception as e:
        if logger: logger.error(f"テキストファイル読み込みエラー: {e}")
        raise FileProcessingError(f"テキストファイルの読み込みに失敗しました:\n{str(e)}")

def process_pdf(logger, file_path):
    """Extracts text from a PDF file (using pypdf)."""
    try:
        if logger: logger.info(f"PDFファイルを処理中: {os.path.basename(file_path)}")

        reader = PdfReader(file_path)
        text_parts = []

        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(f"--- ページ {page_num + 1} ---\n{page_text}")
        
        if not text_parts:
            if logger: logger.warning("PDFからテキストが抽出できませんでした")
            return "（PDFからテキストを抽出できませんでした）"
            
        return "\n\n".join(text_parts)
        
    except Exception as e:
        if logger: logger.error(f"PDF処理エラー: {e}")
        raise FileProcessingError(f"PDFファイルの解析に失敗しました:\n{str(e)}")

def process_image(logger, file_path):
    """Extracts text from an image file using OCR."""
    from PIL import Image
    import pytesseract
    img = None
    try:
        if logger: logger.info(f"画像からテキストを抽出中: {os.path.basename(file_path)}")
        img = Image.open(file_path)
        if img.width > 3000 or img.height > 3000:
            img.thumbnail((3000, 3000), Image.Resampling.LANCZOS)
            if logger: logger.info("画像サイズを縮小しました")
        text = pytesseract.image_to_string(img, lang='jpn+eng')
        if not text or not text.strip():
            return "（画像からテキストを抽出できませんでした）"
        return text.strip()
    except Exception as e:
        if logger: logger.error(f"OCR処理エラー: {e}")
        raise FileProcessingError(f"画像からのテキスト抽出に失敗しました:\n{str(e)}")
    finally:
        if img: img.close()

def process_media(logger, file_path):
    """Transcribes audio/video files."""
    from pydub import AudioSegment
    import whisper
    tmp_path = None
    try:
        if logger: logger.info(f"'{os.path.basename(file_path)}' から音声を抽出中...")
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            tmp_path = tmp_file.name
        audio = AudioSegment.from_file(file_path)
        audio.export(tmp_path, format='wav')
        if logger: logger.info("Whisperで文字起こしを開始します...")
        model = whisper.load_model("base")
        result = model.transcribe(tmp_path, language='ja', verbose=False)
        if logger: logger.info("文字起こしが完了しました。")
        text = result.get('text', '').strip() if result else ''
        if not text:
            return "（音声からテキストを抽出できませんでした）"
        return text
    except Exception as e:
        if logger: logger.error(f"音声/動画処理エラー: {e}")
        raise FileProcessingError(f"音声/動画ファイルの処理に失敗しました:\n{str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception as cleanup_error:
                if logger: logger.warning(f"一時ファイルの削除に失敗: {cleanup_error}")

def download_and_process_pdf(logger, url, queue):
    """Downloads and processes a PDF from a URL."""
    tmp_path = None
    try:
        if logger: logger.info(f"PDFをダウンロード中: {url}")
        headers = { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' }
        response = requests.get(url, timeout=30, headers=headers)
        response.raise_for_status()
        content_type = response.headers.get('Content-Type', '')
        if 'application/pdf' not in content_type.lower():
            if logger: logger.warning(f"PDFではない可能性があります: {content_type}")
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
            tmp_file.write(response.content)
            tmp_path = tmp_file.name
        text = process_pdf(logger, tmp_path)
        if text is None:
            if logger: logger.warning(f"ダウンロードしたPDFの処理に失敗しました: {url}")
            return "（ダウンロードしたPDFの処理に失敗しました）"
        return text
    except requests.RequestException as e:
        if logger: logger.error(f"PDFダウンロードエラー: {e}")
        raise FileProcessingError(f"PDFのダウンロードに失敗しました:\n{str(e)}")
    except Exception as e:
        if logger: logger.error(f"PDF処理エラー: {e}")
        raise FileProcessingError(f"予期せぬエラーが発生しました:\n{str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception as cleanup_error:
                if logger: logger.warning(f"一時ファイルのクリーンアップエラー: {cleanup_error}")