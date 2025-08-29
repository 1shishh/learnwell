# cache_manager.py

import os
import json
from datetime import datetime
import shutil
import uuid

CONVERSATION_DIR = os.path.join(os.path.expanduser('~'), '.learnwell_app', 'cache', 'conversations')
INDEX_FILE = os.path.join(CONVERSATION_DIR, 'index.json')

def init_cache():
    """Initializes the conversation history directory."""
    os.makedirs(CONVERSATION_DIR, exist_ok=True)

def _read_index():
    init_cache()
    if not os.path.exists(INDEX_FILE):
        return {}
    try:
        with open(INDEX_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (IOError, json.JSONDecodeError):
        return {}

def _write_index(index_data):
    init_cache()
    with open(INDEX_FILE, 'w', encoding='utf-8') as f:
        json.dump(index_data, f, ensure_ascii=False, indent=2)

def save_conversation(conversation_id, history, processed_content, title, url=None):
    """Saves conversation history as a JSON file and updates the index."""
    try:
        init_cache()
        if not conversation_id:
            conversation_id = str(uuid.uuid4())

        file_path = os.path.join(CONVERSATION_DIR, f"{conversation_id}.json")
        
        timestamp = datetime.now().isoformat()
        convo_data = {
            'id': conversation_id,
            'title': title,
            'timestamp': timestamp,
            'history': history,
            'processed_content': processed_content,
            'url': url
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(convo_data, f, ensure_ascii=False, indent=2)

        index = _read_index()
        content = processed_content or (history[1]['parts'] if len(history) > 1 else '')
        snippet = (content[:70] + '...') if content and len(content) > 70 else content
        
        index[conversation_id] = {
            'id': conversation_id,
            'title': title,
            'url': url,
            'timestamp': timestamp,
            'snippet': snippet.replace('\n', ' ')
        }
        _write_index(index)
            
        return conversation_id
    except Exception as e:
        print(f"会話履歴の保存エラー: {e}")
        return None

def get_history_list():
    """Gets the list of conversation histories from the index file for sidebar display."""
    try:
        index = _read_index()
        history_list = list(index.values())
        history_list.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        return history_list
    except Exception as e:
        print(f"履歴リスト取得エラー: {e}")
        return []

def rebuild_index():
    """
    Reads all existing conversation files (.json) and rebuilds the index file.
    Used on first launch or if the index file is corrupted.
    """
    print("Rebuilding conversation index...")
    init_cache()
    index = {}
    for filename in os.listdir(CONVERSATION_DIR):
        if filename.endswith('.json') and filename != 'index.json':
            file_path = os.path.join(CONVERSATION_DIR, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                conversation_id = data.get('id')
                if not conversation_id:
                    continue

                content = data.get('processed_content', '')
                snippet = (content[:70] + '...') if content and len(content) > 70 else content

                index[conversation_id] = {
                    'id': conversation_id,
                    'title': data.get('title', '名称未設定のチャット'),
                    'url': data.get('url'),
                    'timestamp': data.get('timestamp'),
                    'snippet': snippet.replace('\n', ' ')
                }
            except Exception as e:
                print(f"Error processing {filename}: {e}")
                continue
    _write_index(index)
    print("Index rebuild complete.")

def ensure_index_exists():
    """If the index file does not exist, rebuilds it."""
    init_cache()
    if not os.path.exists(INDEX_FILE):
        rebuild_index()


def load_conversation(conversation_id):
    """Loads a conversation history from a file."""
    try:
        file_path = os.path.join(CONVERSATION_DIR, f"{conversation_id}.json")
        if not os.path.exists(file_path):
            return None
            
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
            
    except Exception as e:
        print(f"会話履歴の読み込みエラー: {e}")
        return None

def get_cache_info():
    """Gets the number of saved conversations and their total size."""
    try:
        init_cache()
        convo_files = [f for f in os.listdir(CONVERSATION_DIR) if f.endswith('.json')]
        total_size = sum(os.path.getsize(os.path.join(CONVERSATION_DIR, f)) for f in convo_files)
        return {'count': len(convo_files), 'total_size': total_size}
    except Exception as e:
        print(f"キャッシュ情報取得エラー: {e}")
        return {'count': 0, 'total_size': 0}

def clear_all_cache():
    """Deletes all conversation histories."""
    try:
        if os.path.exists(CONVERSATION_DIR):
            shutil.rmtree(CONVERSATION_DIR)
        init_cache()
        return True
    except Exception as e:
        print(f"キャッシュクリアエラー: {e}")
        return False