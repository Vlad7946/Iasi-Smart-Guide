# Iași Smart Guide

**Iași Smart Guide** is a web application for international visitors to **Iași, Romania**. It combines three AI-assisted guides—**Palace of Culture**, **public transport**, and **temporary exhibitions**—in a single-page experience. The frontend uses **vanilla JavaScript** (ES modules and Web Components); the backend is **Flask** with **DeepSeek** (OpenAI-compatible API) and JSON knowledge files. There is **no SQL database**—content and user accounts are stored in JSON files.

---

## Table of contents

- [Overview](#overview)
- [Key features](#key-features)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the app](#running-the-app)
- [User flows](#user-flows)
- [HTTP API reference](#http-api-reference)
- [Knowledge base (JSON)](#knowledge-base-json)
- [Backend modules](#backend-modules)
- [Frontend structure](#frontend-structure)
- [Maintenance scripts](#maintenance-scripts)
- [Editing content](#editing-content)
- [Production deployment](#production-deployment)
- [Security notes](#security-notes)
- [Troubleshooting](#troubleshooting)
- [Acknowledgements](#acknowledgements)

---

## Overview

The app targets **international students and tourists**. Chat replies are generated in **English** by default. Each guide has its own:

- **System prompt** built from structured JSON (injected into DeepSeek on every request)
- **Sidebar** for browsing structured data (rooms, routes, exhibitions)
- **Info panel** for practical details (hours, tickets, contacts)

Conversation history is kept **in memory on the server** (last 20 messages) and is **cleared when switching guides** or when the client sends a different `guide` value on `/chat` or `/set-guide`. For production at scale, replace this with Redis or a database-backed session store.

| Guide | Data file | Scale (approx.) |
|-------|-----------|-----------------|
| Palace of Culture | `palace_data.json` | 14 navigable rooms across floors, 4 museums, ticketing, accessibility, culture |
| Public transport | `transport_data.json` | 9 tram lines, 44 bus lines, hubs, fares, travel tips |
| Temporary exhibitions | `exhibitions_data.json` | **181** exhibitions (2016–2026), with posters in `static/images3/` |

---

## Key features

### AI chat (DeepSeek)

- Model: **`deepseek-chat`** via [DeepSeek API](https://platform.deepseek.com) (`base_url=https://api.deepseek.com`)
- **Guide-specific prompts** include full or filtered JSON context (palace structure, transport network, exhibition subsets)
- **Profile-aware answers**: if the client sends a visitor `profile` with `interests`, recommended rooms and exhibitions are injected into the system prompt
- Responses are **plain text** (markdown stripped server-side)
- **Contextual follow-ups** replace generic closings like “Would you like to know anything else?” (`contextual_follow_ups.py`)
- **Iași local time** (`Europe/Bucharest`) is injected into prompts to reduce timezone hallucinations; assistant history entries with wrong clock times are filtered out before the next API call

### Palace of Culture guide

- Floor/room sidebar with search and filters
- Answers cover navigation, museums, **specific exhibits**, ticketing in **EUR** (with RON payment notes), accessibility, and Moldavian culture
- **Info** button: hours, phone, website, ticket summary from `palace_data.json`

### Public transport guide

- Static network data from `transport_data.json` (CTP Iași–style routes and fares)
- **Optional live data** via [Tranzy Open Data](https://tranzy.dev/) when `TRANZY_API_KEY` is set:
  - Vehicle positions and route snapshots (~20s cache)
  - **Live route cards** in chat (HTML + Leaflet map) when the user mentions tram/bus lines
  - Demo page: `http://localhost:5001/tranzy`
- Network-size questions can be answered **deterministically** without calling the LLM when live data is available
- Route counts in model output can be **corrected** post-generation against JSON + live snapshot

### Temporary exhibitions guide

- Chronological archive (2016–2026) with status: `current`, `past`, `future`
- Sidebar: year groups, search, filters (museum, status, interests/topics)
- Exhibition records link to poster images under `static/images3/`
- **Temporary exhibition ticket** tiers (EUR) from `exhibition_ticketing.py` / JSON metadata
- Listing vs. keyword search: broad “what’s on” questions return a curated overview; specific titles use subset selection to stay within context limits

### Visitor profile and recommendations

- **Guest mode** or **email/password accounts** (Flask sessions, `users.json`)
- Profile: display name, **interests** (from `interests_config.json`), **visit duration**
- `POST /api/recommend` returns ranked **rooms** and **exhibitions** via keyword/room-id scoring (`interest_matching.py`, `compute_recommendations` in `app.py`)
- Profile sync: authenticated users persist profile on the server; guests use `localStorage` (`profile.js`)

### Voice input

1. **Primary:** browser **[Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API)** (`SpeechRecognition`)—no server round-trip when supported
2. **Fallback:** `POST /transcribe` with local **OpenAI Whisper** (`openai-whisper`); requires **ffmpeg**; first request loads the model (`WHISPER_MODEL`, default `base`)

### Authentication

| Endpoint | Description |
|----------|-------------|
| `POST /api/auth/register` | Create account (email, password ≥6 chars, optional display name) |
| `POST /api/auth/login` | Session cookie |
| `POST /api/auth/logout` | Clear session |
| `GET /api/auth/me` | Current user |
| `PUT /api/auth/profile` | Update interests, visit duration, display name |

Passwords are hashed with **Werkzeug** (`generate_password_hash`). Set `FLASK_SECRET_KEY` in production.

---

## Architecture

```mermaid
flowchart TB
    subgraph Browser
        UI[index.html + Web Components]
        WS[Web Speech API]
        LS[localStorage profile]
    end

    subgraph Flask["Flask (app.py)"]
        Routes[HTTP routes]
        Prompts[System prompt builders]
        LLM[DeepSeek client]
        Whisper[Whisper /transcribe]
        Auth[Session auth + users.json]
    end

    subgraph Data
        PD[palace_data.json]
        TD[transport_data.json]
        ED[exhibitions_data.json]
        IC[interests_config.json]
        UJ[users.json]
    end

    subgraph External
        DS[DeepSeek API]
        TZ[Tranzy Open Data API]
    end

    UI --> Routes
    WS --> UI
    LS --> UI
    Routes --> Prompts
    Prompts --> PD & TD & ED & IC
    Routes --> LLM
    LLM --> DS
    Routes --> Whisper
    Routes --> Auth
    Auth --> UJ
    Routes --> TZ
```

**Request flow (chat):**

1. Client sends `POST /chat` with `message`, optional `guide`, optional `profile`
2. Server syncs `current_guide`, may build live transport route cards
3. System prompt is assembled from JSON (+ profile block + live transport context)
4. DeepSeek returns a reply; text is cleaned, follow-ups ensured, transport counts corrected if needed
5. JSON response includes `response`, `guide`, `local_time_iasi`, optional `live_cards_html` and `route_details`

---

## Tech stack

| Layer | Technologies |
|-------|----------------|
| Backend | Python 3.10+, Flask 3, Flask-CORS, `openai` SDK, `python-dotenv`, `requests`, Gunicorn |
| AI | DeepSeek (`deepseek-chat`), optional local Whisper |
| Real-time transport | Tranzy Open Data API, GTFS static cache (`transport_gtfs.py`, `transport_realtime.py`) |
| Frontend | HTML5, CSS (design tokens in `tokens.css`), ES modules, Web Components |
| Maps | Leaflet 1.9 (CDN) for live route cards |
| Icons / fonts | Font Awesome 6, Google Fonts (TASA Orbiter) |
| Storage | JSON files only (no PostgreSQL/MySQL) |

---

## Prerequisites

- **Python 3.10+** recommended (3.9+ may work; Whisper wheel support varies by OS)
- **[DeepSeek API key](https://platform.deepseek.com)** — required to start the dev server (`app.py` exits if missing)
- **ffmpeg** — only if you use server-side `/transcribe`
- **Tranzy API key** — optional; enables live tram/bus maps and richer transport prompts ([register](https://tranzy.dev/accounts))

---

## Installation

```bash
cd Iasi-Smart-Guide-master   # or your clone folder name

python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

Copy environment template:

```bash
cp .env.example .env
```

Edit `.env` and set at least `DEEPSEEK_API_KEY`. See [Configuration](#configuration).

---

## Configuration

Create **`.env`** in the project root (never commit it). Start from `.env.example`:

| Variable | Required | Description |
|----------|----------|-------------|
| `DEEPSEEK_API_KEY` | **Yes** (dev) | Chat completions |
| `FLASK_SECRET_KEY` | Production | Session signing; change from default in `app.py` |
| `WHISPER_MODEL` | No | Whisper size: `tiny`, `base`, `small`, etc. (default `base`) |
| `TRANZY_API_KEY` | No | Live CTP Iași vehicle/route data |
| `TRANZY_AGENCY_ID` | No | Default `1` |
| `TRANZY_CACHE_TTL` | No | Live API cache seconds (default `20`) |
| `TRANZY_STATIC_CACHE_TTL` | No | GTFS stops/shapes cache (default `3600`) |
| `FLASK_ENV`, `FLASK_DEBUG`, `HOST`, `PORT` | No | Documented in `.env.example`; dev server currently uses fixed `host=0.0.0.0`, `port=5001`, `debug=True` in `app.py` unless you change it |

---

## Running the app

```bash
python app.py
```

Open **http://localhost:5001**

- Main app: `/`
- Tranzy live demo: **http://localhost:5001/tranzy**
- Health check: **http://localhost:5001/health**

The dev server runs with `threaded=True`. Press `Ctrl+C` to stop.

---

## User flows

### First visit

1. **Auth view** — sign in, register, **continue as guest**, or open visitor profile
2. **Main menu** — choose Palace, Transport, or Exhibitions
3. Each guide opens a **banner**, **sidebar**, and **chat area**

### Chat

- Type or use the microphone (Web Speech API or Whisper fallback)
- Switching guides calls `/set-guide` (or sends `guide` on `/chat`) and **clears server history**
- Suggested questions: `GET /suggestions`

### Profile

- Select interests and visit duration (`GET /api/interests-config`)
- Recommendations appear on the profile page and influence chat when `profile` is sent with `/chat`
- Logged-in users: profile stored in `users.json` via `PUT /api/auth/profile`

---

## HTTP API reference

### Pages

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Main SPA (`templates/index.html`) |
| `GET` | `/tranzy` | Tranzy live transport demo (`templates/tranzy_demo.html`) |

### Chat and guides

| Method | Path | Body / params | Description |
|--------|------|---------------|-------------|
| `POST` | `/chat` | `{ "message": "...", "guide?": "palace\|transport\|exhibitions", "profile?": { ... } }` | AI reply; max message 500 chars |
| `POST` | `/set-guide` | `{ "guide": "palace\|transport\|exhibitions" }` | Switch context; clear history |
| `POST` | `/reset` | — | Clear conversation history |
| `POST` | `/transcribe` | multipart `audio` | Whisper transcript |
| `GET` | `/suggestions` | — | Sample questions for UX |
| `GET` | `/health` | — | Status + `api_key_loaded` |

### Auth and profile

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/auth/register` | `{ email, password, displayName? }` |
| `POST` | `/api/auth/login` | `{ email, password, displayName? }` |
| `POST` | `/api/auth/logout` | End session |
| `GET` | `/api/auth/me` | `{ authenticated, user }` |
| `PUT` | `/api/auth/profile` | `{ displayName?, interests?, visitDuration? }` (requires session) |
| `GET` | `/api/interests-config` | Interest categories and visit durations |
| `POST` | `/api/recommend` | `{ profile: { interests, visitDuration } }` → `{ exhibitions, rooms }` |

### Data (no-cache headers on API routes)

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/palace-data` | Full palace JSON |
| `GET` | `/api/transport-data` | Transport JSON (may merge live frequencies when Tranzy configured) |
| `GET` | `/api/exhibitions-data` | Exhibitions JSON |
| `GET` | `/palace_data.json`, `/transport_data.json`, `/exhibitions_data.json` | Static fallbacks for frontend fetch |
| `GET` | `/api/transport-realtime` | Live snapshot JSON |
| `GET` | `/api/transport-live-cards` | Live route cards HTML fragment |
| `GET` | `/api/transport-route-detail` | `?line=3&kind=tram` — route detail + map data |

**Chat response fields (selected):** `response`, `success`, `timestamp`, `guide`, `local_time_iasi`, `route_details`, `live_cards_html`

---

## Knowledge base (JSON)

### `palace_data.json`

- `palace_info` — name, location, hours, phone, website, **ticketing** (EUR display, Muzeu.ro links, combined passes, clock tower, representative halls)
- `floors[]` → `rooms[]` — id, name, type, description, highlights, floor, accessibility notes
- `facilities`, `accessibility`, `culture` — food, traditions, practical visitor info
- Museums include `specific_exhibits` for concrete object-level answers

### `transport_data.json`

- `transport_info`, `fare_catalog` — CTP fares and passes (lei)
- `tram_lines`, `bus_lines` — routes, stops, frequency hints, accessibility flags
- `major_stations`, `key_locations`, `travel_tips`

### `exhibitions_data.json`

- `exhibitions_info` — program metadata, temporary ticket block, timeline years
- `exhibitions[]` — per item: `id`, `title`, `status`, `year`, dates, `museum`, descriptions, `image`, `interests`, `topics`, etc.
- Rebuilt from poster filenames via `scripts/build_exhibitions_from_images.py` (convention: `YYYY [future|past] Title.ext`)

### `interests_config.json`

- Defines visitor **interests** (labels, icons, `room_ids`, keywords)
- **Visit durations** with `max_items` caps for recommendations

### `users.json`

- Created at runtime when users register; stores hashed passwords and profiles
- **Back up** if you deploy; add to `.gitignore` if you fork publicly (not listed in repo `.gitignore` by default—avoid committing real user data)

---

## Backend modules

| File | Role |
|------|------|
| `app.py` | Flask app, routes, prompts, DeepSeek, Whisper, auth, recommendations |
| `transport_realtime.py` | Tranzy API client, caching, live snapshot for prompts and APIs |
| `transport_gtfs.py` | GTFS stops/shapes, route detail cards, HTML map rendering, network summary |
| `exhibition_ticketing.py` | Temporary exhibition ticket rules and museum eligibility |
| `interest_matching.py` | Exhibition topics, scoring, `pick_exhibitions`, title/keyword inference |
| `contextual_follow_ups.py` | Per-guide contextual closing questions |

---

## Frontend structure

```
static/js/
├── main.js              # Navigation, chat, guide switching, transport card prefetch
├── data.js              # Fetch JSON; flatten rooms / routes / exhibitions
├── auth.js              # Session API client
├── profile.js           # Profile load/save (local + server)
├── recommendations.js   # POST /api/recommend
├── transport-live-inline.js
├── transport-route-map.js
└── components/
    ├── MainMenu.js, AuthPage.js, ProfilePage.js
    ├── TransportGuide.js, ExhibitionsGuide.js
    ├── banner/            # Banner, InfoButton, ReloadButton, …
    ├── chatarea/          # ChatArea, ChatInput, messages
    └── sidebar/           # Palace, transport, exhibitions sidebars + items
```

**Conventions** (`static/js/readme.txt`): `snake_case` for functions, `CamelCase` for classes/components.

**CSS:** `tokens.css` (design variables), `base.css`, `style.css`, `auth-profile.css`, `profile-pro.css`

**Images:**

- `static/images2/` — legacy/other assets
- `static/images3/` — exhibition posters (source for rebuild script)

---

## Maintenance scripts

Located in `scripts/` (run from project root; read each file’s docstring before use):

| Script | Purpose |
|--------|---------|
| `build_exhibitions_from_images.py` | Regenerate `exhibitions_data.json` from `static/images3/` |
| `audit_exhibition_titles.py` | Check exhibition title consistency |
| `generate_title_overrides.py` | Title override helpers |
| `exhibition_titles_en.py` | English title mappings for posters |
| `rebuild_index.py`, `patch_*.py` | HTML/template maintenance utilities |

After regenerating exhibitions JSON, restart Flask so API routes serve the new file.

---

## Editing content

| What to change | Where |
|----------------|--------|
| Palace rooms, museums, tickets, culture | `palace_data.json` |
| Tram/bus lines, fares, tips | `transport_data.json` |
| Exhibition list and metadata | `exhibitions_data.json` or rebuild from images |
| Interest categories and recommendation limits | `interests_config.json` |
| Exhibitions **Info** panel copy (UI-only) | `static/js/components/ExhibitionsGuide.js` (`showInfo()`) |
| Temporary ticket rules in code | `exhibition_ticketing.py` |

JSON files are **re-read on relevant API calls** (no server restart strictly required for data routes, but restart avoids stale in-process caches if you add any later).

---

## Production deployment

Example with Gunicorn:

```bash
export DEEPSEEK_API_KEY=your_key
export FLASK_SECRET_KEY=your_long_random_secret
gunicorn app:app --bind 0.0.0.0:5001 --workers 2 --timeout 120
```

Recommendations:

- Use HTTPS behind a reverse proxy (nginx, Caddy)
- Set `FLASK_SECRET_KEY` and secure cookies (`SESSION_COOKIE_SECURE=True` behind HTTPS)
- Replace in-memory `conversation_history` with Redis or similar for multi-worker setups
- Whisper is CPU/GPU heavy—disable or isolate `/transcribe` if unused
- Configure `TRANZY_API_KEY` only on hosts that need live transport
- Do not commit `.env` or production `users.json`

---

## Security notes

- **Secrets:** `DEEPSEEK_API_KEY`, `TRANZY_API_KEY`, `FLASK_SECRET_KEY` belong in environment variables only
- **Passwords:** stored as Werkzeug hashes in `users.json`
- **Sessions:** cookie-based; default dev secret is insecure for production
- **No rate limiting** is implemented in the MVP—add reverse-proxy or Flask limits before public exposure
- **Content disclaimer:** museum hours, fares, and exhibition dates should be verified against official sources before commercial or official use

---

## Troubleshooting

| Issue | What to check |
|-------|----------------|
| App exits on start | `DEEPSEEK_API_KEY` missing in `.env` or environment |
| Chat always “palace” | Frontend must send `guide` on `/chat` or call `/set-guide` when switching sections (`main.js`) |
| Stale JSON in browser | Hard refresh; API routes send `Cache-Control: no-store` |
| No live transport maps | `TRANZY_API_KEY` in `.env`; visit `/tranzy` to test |
| “Linia nu a fost găsită” on Railway but works locally | `.env` is not deployed — add `TRANZY_API_KEY` (and `DEEPSEEK_API_KEY`) in **Railway → Variables**, redeploy; test `https://your-app.up.railway.app/tranzy` |
| Whisper / transcribe fails | Install **ffmpeg**; confirm `pip install -r requirements.txt`; try smaller `WHISPER_MODEL=tiny` |
| Wrong “current time” in replies | Server uses `Europe/Bucharest`; history filter drops assistant messages with mismatched clock times |
| Registration errors | Valid email format; password ≥6 characters; duplicate email returns 409 |
| Profile not in chat | Client must send `profile` with non-empty `interests` on `/chat` |

---

## Acknowledgements

Content is inspired by public information about the **Palace of Culture (Palatul Culturii)**, **CTP Iași** public transport, and the **National Museum Complex of Moldavia** exhibition program. Live vehicle data courtesy of **Tranzy Open Data** when configured. Verify all prices, hours, and routes on official sites before relying on them in production.

**Official references (verify before use):**

- Palace: [palatulculturii.ro](https://palatulculturii.ro)
- Tickets: [muzeu.ro](https://muzeu.ro)
- CTP Iași: [sctpiasi.ro](https://www.sctpiasi.ro)
- Tranzy: [tranzy.dev](https://tranzy.dev)

---

## License

No license file is included in this repository. Add one if you plan to distribute or open-source the project.
