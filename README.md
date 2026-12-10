# Language Translation Tool (CodeAlpha AI Internship — Task 1)

A Python Flask web application for translating text across 90+ languages with automatic language detection, copy-to-clipboard, and text-to-speech support.

## Features

- **Source & Target Language Selection** with **Auto Detect** and **Swap Languages** (`⇄`)
- **Python Flask Backend** (`/api/translate`) powered by Google Translate API with automatic MyMemory API fallback
- **Copy to Clipboard** button with visual toast feedback
- **Text-to-Speech (TTS)** with **Speak** and **Stop** controls
- **Character Counter**, **Clear** button, and **`Ctrl + Enter`** shortcut to translate
- Also includes a standalone browser-only version in `index.html`

## Project Structure

```text
language_translation_tool/
├── app.py              # Flask server and translation API integration
├── templates/
│   └── index.html      # Web UI served by Flask
├── test_app.py         # Unit tests
├── requirements.txt    # Python dependencies
├── index.html          # Standalone HTML/JS version (no Python required)
└── README.md
```

## Setup & Run

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the Flask app:
   ```bash
   python app.py
   ```

3. Open your browser to:
   ```
   http://127.0.0.1:5000
   ```

## Run Tests

```bash
python -m unittest -v
```
