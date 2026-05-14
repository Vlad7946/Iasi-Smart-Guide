# Iași Smart Guide

Web application for visitors to **Iași, Romania**: a single-page experience with three AI-assisted guides—**Palace of Culture**, **public transport**, and **temporary exhibitions** at the Palace. The UI is built with **vanilla JavaScript** (Web Components); the backend is **Flask** with **DeepSeek** (OpenAI-compatible HTTP API) and JSON knowledge files—no database.

---

## What you get

| Module | Data | Behaviour |
|--------|------|-----------|
| **Palace of Culture** | `palace_data.json` | Chat answers use palace rooms, museums, facilities, accessibility, culture, and ticketing. Sidebar to browse rooms by floor/type; **Info** shows hours, contacts, and ticket summary from JSON. |
| **Public transportation** | `transport_data.json` | Chat about trams/buses; sidebar for routes and filters. |
| **Temporary exhibitions** | `exhibitions_data.json` | Chat about current/past/upcoming exhibitions; sidebar with search and filters; **Info** shows practical notes and temporary-exhibition ticket tiers. |

Conversation context is **in-memory** on the server and is **cleared when you switch guide** (`/set-guide`). For production, replace with Redis or similar if you need persistence.

**Voice input** uses the browser’s **[Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API)** (`SpeechRecognition`) as the **primary** path—no server round-trip for dictation when the browser supports it. **Optional fallback:** `POST /transcribe` uses **local OpenAI Whisper** (`openai-whisper`); first use downloads/loads the model (see `WHISPER_MODEL` in `app.py` / env).

---

## Tech stack

- **Backend:** Python 3, Flask, Flask-CORS, `openai` SDK → DeepSeek base URL, `python-dotenv`, Gunicorn (for deployment)
- **Speech:** **Web Speech API** in the frontend (primary); **`openai-whisper`** on the server for optional `/transcribe` fallback (local CPU/GPU)
- **Frontend:** `templates/index.html`, `static/css/`, `static/js/` (ES modules + Web Components)
- **Knowledge:** `palace_data.json`, `transport_data.json`, `exhibitions_data.json` (re-read on relevant API calls)

---

## Prerequisites

- **Python 3.10+** recommended (3.9+ may work; Whisper wheels vary by platform)
- **[DeepSeek](https://platform.deepseek.com) API key** for chat

---

## Quick start

```bash
cd Iasi-Smart-Guide-master   # or your clone folder name

python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

Create a **`.env`** file in the project root (you can start from `.env.example`):

```env
DEEPSEEK_API_KEY=your_key_here
```

Do **not** commit real keys. Keep `.env` gitignored.

```bash
python app.py
```

Open **http://localhost:5001** (port is set in `app.py` under `app.run(..., port=5001)`).

---

## Environment variables

| Variable | Required | Purpose |
|----------|----------|---------|
| `DEEPSEEK_API_KEY` | **Yes** (for `python app.py`) | Chat completions via DeepSeek |
| `WHISPER_MODEL` | No | Whisper size label, default `base` (see `app.py`) |
| `FLASK_ENV`, `FLASK_DEBUG`, `HOST`, `PORT` | No | Shown in `.env.example`; the dev entrypoint currently uses fixed `debug=True`, `host=0.0.0.0`, `port=5001` unless you change `app.py` |

---

## HTTP API (summary)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Main SPA (HTML) |
| `POST` | `/chat` | JSON `{"message":"..."}` → model reply (uses current guide context) |
| `POST` | `/set-guide` | JSON `{"guide":"palace"|"transport"|"exhibitions"}` → switch context and clear history |
| `POST` | `/reset` | Clear conversation history |
| `POST` | `/transcribe` | Multipart form field `audio` → local Whisper transcript |
| `GET` | `/health` | Status + whether `DEEPSEEK_API_KEY` is loaded |
| `GET` | `/suggestions` | Sample question list for UX |
| `GET` | `/api/palace-data` | Full palace JSON (no-store headers) |
| `GET` | `/api/transport-data` | Transport JSON |
| `GET` | `/api/exhibitions-data` | Exhibitions JSON |
| `GET` | `/palace_data.json`, `/transport_data.json`, `/exhibitions_data.json` | Fallback JSON mirrors used by the frontend if the `/api/*` routes fail |

---

## Project layout

```
├── app.py                 # Flask app, prompts, DeepSeek, Whisper, routes
├── requirements.txt
├── .env.example           # Template only — use your own secrets in .env
├── palace_data.json       # Palace: floors/rooms, museums, ticketing, culture, …
├── transport_data.json    # Tram/bus routes and metadata
├── exhibitions_data.json  # Temporary exhibitions list and fields
├── templates/
│   └── index.html         # Shell + templates for banners, sidebars, chats
└── static/
    ├── css/style.css
    └── js/
        ├── main.js        # Navigation, chat, guide switching, room/route handlers
        ├── data.js        # Fetch JSON + flatten rooms/routes/exhibitions
        └── components/    # Web Components (ChatArea, sidebars, banners, …)
```

The **Palace** sidebar lists **rooms** defined under `floors` in `palace_data.json` (museums, halls, clock tower, outdoor statue, etc.), not a fixed “9 rooms”—the exact count depends on that file.

---

## Editing content

- **Palace answers & Info panel:** update `palace_data.json` (including `palace_info.ticketing` for ticket copy).
- **Transport:** update `transport_data.json`.
- **Exhibitions:** update `exhibitions_data.json`; **Info** copy for exhibitions is in `static/js/components/ExhibitionsGuide.js` (`showInfo()`).

Restart Flask after JSON edits (or rely on per-request reload where implemented).

---

## Production run (example)

```bash
gunicorn app:app --bind 0.0.0.0:5001
```

Set `DEEPSEEK_API_KEY` in the process environment. Tune workers/timeouts for your host. Whisper is heavy; if you do not need voice, you can avoid loading it by not calling `/transcribe` (the model is still loaded on first transcription request).

---

## Troubleshooting

- **`DEEPSEEK_API_KEY not found`:** create `.env` in the project root or export the variable before starting Python.
- **Stale UI data:** hard-refresh the browser; palace/transport/exhibition endpoints send no-cache headers.
- **Chat always “palace”:** ensure the frontend called `/set-guide` when changing section (see `main.js` flow).
- **Whisper errors:** confirm `pip install -r requirements.txt` succeeded on your OS/Python version; try a smaller `WHISPER_MODEL` (e.g. `tiny`).

---

## Acknowledgements

Content is inspired by public information about the **Palace of Culture (Palatul Culturii)**, **RATP Iași**-style transport, and museum programming—verify details before using in a commercial or official capacity.
