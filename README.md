# Learnwell

An AI-powered desktop application for content summarization and chat using Google Gemini API. Process various file formats including PDFs, images, audio, video, and YouTube content.

## Features

- **Multi-format Support**: PDF, images (OCR), audio/video files, text files
- **YouTube Integration**: Automatic transcription and summarization
- **Real-time Chat**: Chat with AI about processed content
- **Smart Categorization**: Automatically categorizes content (lectures, conversations, news, gaming)
- **Conversation History**: Save and manage chat sessions
- **Streaming Responses**: Real-time AI response display
- **Multi-language Support**: Output in multiple languages
- **Performance Optimized**: Efficient processing with progress indicators

## Requirements

- Python 3.9+
- Google Gemini API Key (free tier available)
- Windows/macOS/Linux

## Installation

1. **Clone the repository**
```bash
git clone https://github.com/1shishh/learnwell.git
cd learnwell
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Get your Gemini API Key**
   - Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
   - Create a new API key
   - Keep it secure for the next step

4. **Run the application**
```bash
python main.py
```

## Usage

### First Time Setup
1. Launch the application
2. Click "Settings" to configure your Gemini API key
3. Select your preferred AI model and output language

### Processing Content
- **Files**: Drag and drop or use the file button to select documents
- **URLs**: Paste YouTube URLs or web links directly
- **Chat**: Ask questions about processed content

### Supported Formats
- **Documents**: PDF, TXT, MD, HTML, etc.
- **Images**: PNG, JPG, JPEG (with OCR)
- **Audio/Video**: MP3, MP4, WAV, M4A, etc.
- **Web**: YouTube videos, websites

### Features Overview
- **Automatic Processing**: Files are automatically categorized and summarized
- **Interactive Chat**: Continue conversations about the content
- **History Management**: Access previous sessions from the sidebar
- **Multi-language**: Generate summaries in different languages
- **Performance Monitoring**: Built-in optimization for large files

## Configuration

The application stores configuration in `~/.learnwell_app/`:
- `config.json`: Application settings
- `.env`: API keys (automatically created)
- `cache/`: Conversation history and cache

## Optional Dependencies

Some features require additional libraries that will be installed automatically when needed:

- **Audio/Video Processing**: `pydub`, `faster-whisper`
- **OCR (Image Text Recognition)**: `pytesseract`, `Pillow`  
- **PDF Processing**: `pypdf`
- **YouTube Downloads**: `yt-dlp`

## Privacy & Security

- **API Keys**: Stored locally and encrypted
- **Content**: Processed locally, only text sent to Gemini API
- **No Data Collection**: No user data is transmitted to external services except Google Gemini API

## Troubleshooting

### Common Issues

**"FFmpeg not found" warning**
- The app will offer to download FFmpeg automatically on first run
- Required for audio/video processing

**Missing dependencies**
- The app will prompt to install required libraries automatically
- Ensure internet connection for automatic installation

**API Key issues**
- Verify your Gemini API key is valid
- Check API quota limits in Google AI Studio

## Development

### Project Structure
```
learnwell/
├── main.py              # Application entry point
├── app.py               # Main application logic
├── worker.py            # Background processing
├── config.py            # Configuration constants
├── cache_manager.py     # Conversation management
├── file_processor.py    # File processing utilities
├── widgets/             # UI components
│   ├── chat_widget.py
│   ├── settings_dialog.py
│   └── ...
└── styles.py           # UI styling
```

### Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Built with PySide6 (Qt for Python)
- Powered by Google Gemini AI
- Uses OpenAI Whisper for speech recognition
- FFmpeg for media processing

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review your API key setup
3. Ensure all dependencies are installed
4. Check the application logs in `~/.learnwell_app/`

For bugs or feature requests, please open an issue on GitHub.