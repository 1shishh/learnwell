# worker.py

import re
import tempfile
import os
import google.generativeai as genai
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import traceback
import sys
import threading

from config import CHUNK_SUMMARY_PROMPT, CHAT_PROMPT, CLASSIFICATION_PROMPT, AUTO_PROMPTS
from file_processor import LibraryNotAvailableError, FileProcessingError, LIBRARY_MAP
import utils

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    import yt_dlp
    YT_DLP_AVAILABLE = True
except ImportError:
    YT_DLP_AVAILABLE = False

try:
    import torch
    GPU_AVAILABLE = torch.cuda.is_available()
except ImportError:
    GPU_AVAILABLE = False

whisper_models = {}

def get_whisper_model(model_name: str, logger):
    """
    Retrieves a Whisper model from cache, or loads a new one if necessary.
    Automatically uses GPU if available.
    """
    device = "cuda" if GPU_AVAILABLE else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"

    model_key = f"{model_name}_{device}"
    if model_key not in whisper_models:
        logger.info(f"Loading Whisper model '{model_name}' on device '{device}'...")
        try:
            whisper_models[model_key] = WhisperModel(model_name, device=device, compute_type=compute_type)
            logger.info("Model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            if device == "cuda":
                logger.info("Falling back to CPU...")
                device = "cpu"
                compute_type = "int8"
                model_key = f"{model_name}_{device}"
                whisper_models[model_key] = WhisperModel(model_name, device=device, compute_type=compute_type)
            else:
                raise e 
    
    return whisper_models[model_key]


def run_worker_process(queue, settings):
    import file_processor

    try:
        logger = utils.setup_logging()
        
        try:
            queue.put(('status_update', ('処理を開始しています...', True)))
        except:
            pass
        
        genai.configure(api_key=settings['api_key'])
        model = genai.GenerativeModel(settings['model'])
        queue.put(('progress_percent', 5))

        if settings.get('is_chat_mode', False):
            _run_chat_mode(queue, model, settings)
        else:
            _run_summary_mode(queue, model, settings, logger)

    except (LibraryNotAvailableError, FileProcessingError) as e:
        try:
            queue.put(('status_update', ('', False)))
        except:
            pass
        error_type = 'warning' if isinstance(e, LibraryNotAvailableError) else 'critical'
        queue.put(('message_box_request', ("処理エラー", str(e), error_type)))
        queue.put(('error', f'❌ {str(e)}'))
    except Exception as e:
        try:
            queue.put(('status_update', ('', False)))
        except:
            pass
        error_details = f"{e}\n\n{traceback.format_exc()}"
        queue.put(('error', f'❌ 処理中に予期せぬエラーが発生しました。\n詳細: {error_details}\n'))
    finally:
        try:
            queue.put(('status_update', ('', False)))
            queue.put(('process_finished', None))
        except:
            pass


def _run_summary_mode(queue, model, settings, logger):
    transcript_text = settings.get('content_text')
    import file_processor

    if not transcript_text:
        url_or_path = settings.get('video_url')
        if os.path.exists(url_or_path):
            try:
                queue.put(('status_update', (f"ファイルを処理中: {os.path.basename(url_or_path)}...", True)))
            except:
                pass
            try:
                if _is_media_file(url_or_path):
                    transcript_text = _process_media_with_progress(logger, url_or_path, queue, settings)
                else:
                    transcript_text = file_processor.process_file(logger, url_or_path, queue)
            except LibraryNotAvailableError as e:
                try:
                    queue.put(('status_update', ('', False)))
                except:
                    pass
                queue.put(('install_request', e.args[0]))
                return
            try:
                queue.put(('status_update', ("", False)))
            except:
                pass
        else:
            youtube_match = re.search(r'(?:v=|\/|embed\/|shorts\/|youtu\.be\/)([a-zA-Z0-9_-]{11})', url_or_path)
            if youtube_match:
                video_id = youtube_match.group(1)
                try:
                    whisper_model_name = settings.get('whisper_model', 'tiny')
                    transcript_text = _get_transcript_with_ytdlp_whisper_progress(queue, video_id, settings["output_language"], whisper_model_name, logger)
                except Exception as e1:
                    queue.put(('error', f'⚠️ 音声認識失敗: {e1}\n'))
                    try:
                        transcript_text = _get_basic_video_info(queue, video_id)
                    except Exception as e2:
                        try:
                            queue.put(('status_update', ('', False)))
                        except:
                            pass
                        queue.put(('error', f'❌ 動画処理失敗: {e2}\n'))
                        return
            elif url_or_path.lower().endswith('.pdf'):
                try:
                    queue.put(('status_update', ("PDFをダウンロードして処理中...", True)))
                except:
                    pass
                try:
                    transcript_text = file_processor.download_and_process_pdf(logger, url_or_path, queue)
                except LibraryNotAvailableError as e:
                    try:
                        queue.put(('status_update', ('', False)))
                    except:
                        pass
                    queue.put(('install_request', e.args[0]))
                    return
                try:
                    queue.put(('status_update', ("", False)))
                except:
                    pass
            else:
                try:
                    queue.put(('status_update', ("Webサイトからテキストを抽出中...", True)))
                except:
                    pass
                transcript_text = _get_website_text(queue, url_or_path)
                try:
                    queue.put(('status_update', ("", False)))
                except:
                    pass

    if transcript_text is None:
        try:
            queue.put(('status_update', ('', False)))
        except:
            pass
        queue.put(('error', '❌ コンテンツの取得に失敗しました。'))
        return

    queue.put(('progress_percent', 20))

    try:
        queue.put(('status_update', ("AIがコンテンツのタイプを分析中...", True)))
    except:
        pass
    
    try:
        classification_model = genai.GenerativeModel('gemini-1.5-flash-latest')
        classification_prompt = CLASSIFICATION_PROMPT.format(transcript_text=transcript_text[:10000])
        response = classification_model.generate_content(classification_prompt)
        category = response.text.strip()
        
        if category not in AUTO_PROMPTS:
            category = "CONVERSATION"
    except Exception as e:
        category = "CONVERSATION"
    
    try:
        queue.put(('status_update', ("", False)))
    except:
        pass
    queue.put(('progress_percent', 30))
    
    prompt_template = AUTO_PROMPTS[category]
    
    try:
        queue.put(('status_update', ("AIが要約を生成中...", True)))
    except:
        pass
    
    if settings.get('use_chunk_mode', False):
        _run_chunk_mode(queue, model, transcript_text, prompt_template, settings)
    else:
        _run_direct_mode(queue, model, transcript_text, prompt_template, settings)
    
    try:
        queue.put(('status_update', ("", False)))
    except:
        pass


def _is_media_file(file_path):
    media_extensions = ['.mp3', '.wav', '.m4a', '.flac', '.mp4', '.avi', '.mov', '.mkv', '.webm']
    return any(file_path.lower().endswith(ext) for ext in media_extensions)


def _process_media_with_progress(logger, file_path, queue, settings):
    import file_processor
    if not file_processor.AUDIO_AVAILABLE:
        raise LibraryNotAvailableError("pydub")
    if not WHISPER_AVAILABLE:
        raise LibraryNotAvailableError("whisper")
    
    from pydub import AudioSegment
    tmp_path = None
    
    try:
        if logger: logger.info(f"'{os.path.basename(file_path)}' から音声を抽出中...")
        queue.put(('status_update', ("音声データを抽出中...", True)))
        queue.put(('progress_percent', 10))
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            tmp_path = tmp_file.name
        
        audio = AudioSegment.from_file(file_path)
        queue.put(('progress_percent', 15))
        
        audio.export(tmp_path, format='wav')
        queue.put(('progress_percent', 20))
        
        queue.put(('status_update', ("音声認識モデルを準備中...", True)))
        whisper_model_name = settings.get('whisper_model', 'tiny')

        model = get_whisper_model(whisper_model_name, logger)
        
        queue.put(('progress_percent', 30))
        
        queue.put(('status_update', ("音声を文字に変換中...", True)))
        
        result = _transcribe_with_progress(model, tmp_path, queue, start_percent=30, end_percent=90)
        
        if logger: logger.info("文字起こしが完了しました。")
        
        text = result.get('text', '').strip() if result else ''
        if not text:
            return "（音声からテキストを抽出できませんでした）"
        
        queue.put(('progress_percent', 95))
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


def _transcribe_with_progress(model, audio_path, queue, start_percent=30, end_percent=90):
    from pydub import AudioSegment
    
    try:
        audio = AudioSegment.from_file(audio_path)
    except Exception as e:
        raise Exception(f"音声ファイルの再生時間取得に失敗しました: {e}")
    
    duration_seconds = len(audio) / 1000.0
    progress_range = end_percent - start_percent
    current_progress = [start_percent]
    
    stop_event = threading.Event()
    
    def update_progress():
        elapsed = 0
        estimated_duration = duration_seconds * 0.2 if duration_seconds > 0 else 10
        while not stop_event.is_set():
            time.sleep(0.5)
            elapsed += 0.5
            estimated_progress = min(1.0, elapsed / estimated_duration)
            new_percent = int(start_percent + (progress_range * estimated_progress * 0.9))
            if new_percent > current_progress[0]:
                current_progress[0] = new_percent
                queue.put(('progress_percent', new_percent))
    
    progress_thread = threading.Thread(target=update_progress)
    progress_thread.start()
    
    try:
        segments, info = model.transcribe(audio_path, language="ja")
        text = "".join(segment.text for segment in segments)
        result = {"text": text}
        return result
    finally:
        stop_event.set()
        progress_thread.join(timeout=1)
        queue.put(('progress_percent', end_percent))


def _get_transcript_with_ytdlp_whisper_progress(queue, video_id: str, language: str, whisper_model_name: str, logger):
    if not WHISPER_AVAILABLE: 
        raise LibraryNotAvailableError("whisper")
    if not YT_DLP_AVAILABLE: 
        raise LibraryNotAvailableError("yt-dlp")
    
    temp_dir = None
    try:
        queue.put(('status_update', ("YouTubeから音声をダウンロード中...", True)))
        queue.put(('progress_percent', 5))
        
        temp_dir = tempfile.mkdtemp()
        
        def download_hook(d):
            if d['status'] == 'downloading':
                try:
                    percent = d.get('downloaded_bytes', 0) / d.get('total_bytes', 1)
                    progress = int(5 + (35 * percent))
                    queue.put(('progress_percent', progress))
                except:
                    pass
        
        ydl_opts = {
            'format': 'bestaudio[ext=m4a]/bestaudio[ext=mp4]/bestaudio',
            'outtmpl': os.path.join(temp_dir, f'{video_id}.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'extractaudio': True,
            'audioformat': 'm4a',
            'postprocessor_args': ['-ac', '1', '-ar', '16000'],
            'progress_hooks': [download_hook],
        }
        
        video_url = f'https://www.youtube.com/watch?v={video_id}'
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
        
        import glob
        audio_files = glob.glob(os.path.join(temp_dir, f'{video_id}.*'))
        if not audio_files:
            raise FileProcessingError("音声ファイルのダウンロードに失敗")
        
        queue.put(('progress_percent', 40))
        
        queue.put(('status_update', ("音声認識モデルを準備中...", True)))
        model = get_whisper_model(whisper_model_name, logger)

        queue.put(('progress_percent', 50))
        
        queue.put(('status_update', ("音声データを文字に変換中...", True)))
        
        result = _transcribe_with_progress(model, audio_files[0], queue, start_percent=50, end_percent=90)
        
        transcript_text = result.get('text', '').strip()
        if not transcript_text:
            raise FileProcessingError("音声認識結果が空でした。")
        
        queue.put(('progress_percent', 95))
        queue.put(('status_update', ("", False)))
        
        return transcript_text
        
    finally:
        if temp_dir and os.path.exists(temp_dir):
            import shutil
            shutil.rmtree(temp_dir)

def _get_basic_video_info(queue, video_id: str) -> str:
    try:
        queue.put(('status_update', ("動画の基本情報を取得中...", True)))
        video_url = f'https://www.youtube.com/watch?v={video_id}'
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(video_url, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        title_match = re.search(r'<title>([^<]+)</title>', response.text)
        title = title_match.group(1) if title_match else "タイトル不明"
        desc_pattern = r'"shortDescription":"([^"]*)"'
        desc_match = re.search(desc_pattern, response.text)
        description = desc_match.group(1) if desc_match else ""
        basic_info = f"動画タイトル: {title}\n説明: {description[:500]}..."
        queue.put(('status_update', ("", False)))
        if len(basic_info) < 100: raise FileProcessingError("十分な情報を取得できませんでした")
        return basic_info
    except Exception as e:
        queue.put(('status_update', ("", False)))
        raise Exception(f"基本情報取得エラー: {e}")


def _run_chat_mode(queue, model, settings):
    queue.put(('status_update', ('AIとの対話を準備中...', True)))
    queue.put(('progress_percent', 25))
    history = settings['chat_history']
    document_context = settings['document_context']
    output_language = settings['output_language']
    system_prompt = CHAT_PROMPT.format(
        document_context=document_context,
        output_language=output_language
    )
    gemini_history = []
    for message in history:
        role = 'user' if message['role'] == 'user' else 'model'
        gemini_history.append({'role': role, 'parts': [message['parts']]})
    try:
        queue.put(('status_update', ('AIが回答を生成中...', True)))
        user_prompt = gemini_history.pop()['parts'][0]
        chat_session = model.start_chat(history=gemini_history)
        stream = chat_session.send_message(
            f"{system_prompt}\n\nユーザーの質問: {user_prompt}",
            stream=True
        )
        full_text_chunks = []
        for chunk in stream:
            if chunk.text:
                queue.put(('partial_result', chunk.text))
                full_text_chunks.append(chunk.text)
        queue.put(('status_update', ('', False)))
        queue.put(('finished', "".join(full_text_chunks)))
    except Exception as e:
        queue.put(('status_update', ('', False)))
        raise Exception(f"❌ チャットAPIエラー: {e}")


def _get_website_text(queue, url):
    try:
        headers = {'User-agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        for script in soup(["script", "style"]):
            script.decompose()
        return soup.get_text(separator='\n', strip=True)
    except Exception as e:
        queue.put(('error', f'❌ Webサイトのコンテンツ取得エラー: {e}\n'))
        return None


def _run_direct_mode(queue, model, transcript_text, prompt_template, settings):
    final_prompt = prompt_template.replace("{transcript_text}", transcript_text)
    final_prompt = final_prompt.replace("{output_language}", settings['output_language'])
    final_prompt += "\n\n要約の最後に、必ず以下のフォーマットで30文字程度のタイトルを付けてください。\n[TITLE: (ここにタイトル)]"
    
    try:
        stream = model.generate_content(final_prompt, stream=True)
        full_text_chunks = []
        for chunk in stream:
            if chunk.text:
                queue.put(('partial_result', chunk.text))
                full_text_chunks.append(chunk.text)
        
        full_summary = "".join(full_text_chunks)
        
        title = "名称未設定の要約"
        body = full_summary
        title_match = re.search(r'\[TITLE:\s*(.*?)\]', full_summary, re.IGNORECASE | re.DOTALL)
        if title_match:
            title = title_match.group(1).strip()
            body = full_summary.replace(title_match.group(0), '').strip()
            
        queue.put(('finished', (body, title)))

    except Exception as e:
        raise Exception(f"❌ Gemini APIエラー: {e}")


def _run_chunk_mode(queue, model, transcript_text, prompt_template, settings):
    chunk_size = settings['chunk_size']
    chunks = [transcript_text[i:i + chunk_size] for i in range(0, len(transcript_text), chunk_size)]
    queue.put(('status_update', (f"{len(chunks)}個のチャンクを並列処理中...", True)))

    def summarize_chunk(index, chunk_text_local):
        prompt = CHUNK_SUMMARY_PROMPT.format(chunk_text=chunk_text_local)
        response = model.generate_content(prompt)
        return index, response.text

    summaries = [None] * len(chunks)
    with ThreadPoolExecutor(max_workers=settings['max_workers']) as executor:
        future_to_index = {executor.submit(summarize_chunk, i, chunk): i for i, chunk in enumerate(chunks)}
        for future in as_completed(future_to_index):
            index, summary = future.result()
            summaries[index] = summary
    
    queue.put(('status_update', ("最終要約を生成中...", True)))
    combined_summaries = "\n\n---\n\n".join(s for s in summaries if s)
    
    final_prompt = prompt_template.replace("{transcript_text}", combined_summaries)
    final_prompt = final_prompt.replace("{output_language}", settings['output_language'])
    final_prompt += "\n\n要約の最後に、必ず以下のフォーマットで30文字程度のタイトルを付けてください。\n[TITLE: (ここにタイトル)]"
    
    try:
        stream = model.generate_content(final_prompt, stream=True)
        full_text_chunks = []
        for chunk in stream:
            if chunk.text:
                queue.put(('partial_result', chunk.text))
                full_text_chunks.append(chunk.text)

        full_summary = "".join(full_text_chunks)
        
        title = "名称未設定の要約"
        body = full_summary
        title_match = re.search(r'\[TITLE:\s*(.*?)\]', full_summary, re.IGNORECASE | re.DOTALL)
        if title_match:
            title = title_match.group(1).strip()
            body = full_summary.replace(title_match.group(0), '').strip()
            
        queue.put(('finished', (body, title)))

    except Exception as e:
        raise Exception(f"❌ Gemini APIエラー（最終要約時）: {e}")