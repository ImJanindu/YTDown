# YTDown

> A sleek, minimalist glassmorphic web application for downloading **YouTube videos**, **Shorts**, **YouTube playlists**, **YouTube Music songs**, and **YouTube Music playlists**.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-38BDF8?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-f43f5e.svg)](LICENSE)

---

## Features

- **Minimalist Glassmorphic UI** — Frosted translucent surfaces, rounded geometry, subtle ambient lighting, and zero visual clutter. Starts with a single centered URL input box and progressively reveals controls only when needed.
- **Automatic Link Detection** — Paste any supported link and YTDown automatically identifies:
  - **YouTube Videos & Shorts** (`youtube.com/watch`, `youtu.be`, `youtube.com/shorts`)
  - **YouTube Playlists** (`youtube.com/playlist`, plus 1-click *Single / Full Playlist* switching when a video URL carries `&list=`)
  - **YouTube Music Tracks** (`music.youtube.com/watch`)
  - **YouTube Music Playlists & Albums** (`music.youtube.com/playlist`, `music.youtube.com/browse`)
- **Smart Dynamic Quality Selection**:
  - **YouTube Music** defaults directly to **MP3 Audio** with selectable bitrates (**128 kbps**, **192 kbps**, **256 kbps**, **320 kbps**), estimated file sizes, metadata tags, and embedded cover art.
  - **YouTube Videos** dynamically list available resolutions (from **360p** up to **1080p Full HD**, **1440p 2K**, and **2160p 4K UHD**) with combined video+audio file size estimates, plus an optional **MP3 Audio** toggle.
- **Real-Time Download Telemetry (SSE)** — Smooth animated progress bar displaying live percentage, **downloaded / total file size**, **transfer speed**, and **time remaining (ETA)**.
- **Graceful Playlist Handling** — Displays total item count, collapsible track selection drawer, live **`Downloading 1 of N`** item progress alongside overall playlist progress, automatic per-playlist subfolders, and fault-tolerant skipping of private/unavailable entries.
- **Local Save & Instant Access** — Saves directly into `Downloads/YTDown` with one-click **Open Folder** and **Save Copy** actions.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite 6, Tailwind CSS v4, Lucide Icons |
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2, Server-Sent Events (SSE) |
| **Media Engine** | `yt-dlp` (Python SDK) + `FFmpeg` (DASH video/audio muxing & MP3 encoding) |

---

## Project Structure

```text
YTDown/
├── start.ps1                     # One-command dev launcher (backend + frontend)
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, SPA static mount
│   │   ├── config.py             # Metadata, FFmpeg/JS runtime auto-detection
│   │   ├── schemas/media.py      # Pydantic API & SSE schemas
│   │   ├── services/
│   │   │   ├── url_detector.py   # YouTube & YT Music URL classifier
│   │   │   ├── analyzer.py       # yt-dlp metadata & quality extractor
│   │   │   └── downloader.py     # Async download manager & playlist engine
│   │   └── routers/              # /api/system, /api/analyze, /api/downloads
│   └── tests/                    # Pytest unit & SSE integration test suite
└── frontend/
    ├── vite.config.ts
    └── src/
        ├── styles/glass.css      # Glassmorphism design tokens & animations
        ├── services/api.ts       # REST + SSE EventSource client
        ├── utils/formatters.ts   # Bytes, speed, duration & ETA formatters
        └── components/           # Minimalist 3-stage UI & glass modals
```

---

## Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 20+**
- **FFmpeg** (for merging HD/4K video+audio streams and converting audio to MP3):
  ```powershell
  winget install --id Gyan.FFmpeg -e
  ```

### 1. Install Backend Dependencies

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 2. Install Frontend Dependencies

```powershell
cd frontend
npm install
cd ..
```

### 3. Run YTDown

**Development mode (hot reload):**

```powershell
.\start.ps1
```

Then open **http://localhost:5173** in your browser.

**Production / Single-Port mode:**

```powershell
cd frontend
npm run build
cd ..\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then open **http://127.0.0.1:8000**.

---

## Configuration (`.env`)

YTDown automatically loads a `.env` file from the project root (or `backend/.env`) on startup. Copy the template to get started:

```powershell
Copy-Item .env.example .env
```

| Variable | Description | Default |
| :--- | :--- | :--- |
| `YTDOWN_OUTPUT_DIR` | Custom directory where downloaded media files are saved. | `~/Downloads/YTDown` |
| `YTDOWN_COOKIES_FILE` | Path to a Netscape-format `cookies.txt` file if YouTube prompts for sign-in verification on your network (supports absolute paths, `~`, or paths relative to the project root). | *(unset)* |

### Using YouTube Cookies (`cookies.txt`)

If YouTube requests sign-in verification from your network:

1. Export your YouTube session in **Netscape format** (`cookies.txt`) from a fresh Incognito/Private window (see the official [yt-dlp guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies)) and close the private window right afterward.
2. Save `cookies.txt` outside the repository (e.g., `C:\Users\<YourName>\.ytdown\cookies.txt`).
3. Set it in your `.env` file using single quotes on Windows so backslashes and spaces are preserved:

```dotenv
YTDOWN_COOKIES_FILE='C:\Users\<YourName>\.ytdown\cookies.txt'
```

> **Security:** Both `.env` and `*cookies*.txt` are listed in `.gitignore`. Never commit or share your cookies file.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/system/info` | App metadata, version, `yt-dlp` version, `FFmpeg` status, and download path |
| `POST` | `/api/analyze` | Auto-detect media source and return available video resolutions / MP3 bitrates |
| `POST` | `/api/downloads` | Start a single or playlist download job and return `{ job_id }` |
| `GET` | `/api/downloads/{job_id}/events` | Server-Sent Events (SSE) live progress stream |
| `POST` | `/api/downloads/{job_id}/cancel` | Cancel an active download job and clean up `.part` files |
| `GET` | `/api/downloads/{job_id}/file` | Download the completed single file via browser |
| `POST` | `/api/downloads/{job_id}/open-folder` | Open the downloaded file or playlist folder in the OS file explorer |

---

## Running Tests

**Backend unit & SSE integration tests:**

```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m pytest -v
```

**Frontend TypeScript & production bundle check:**

```powershell
cd frontend
npm run build
```

---

## Developer

Created by **Janindu Malshan**

- **GitHub:** [github.com/imjanindu](https://github.com/imjanindu)
- **LinkedIn:** [linkedin.com/in/imjanindu](https://linkedin.com/in/imjanindu)
- **Email:** [janindumalshan123@gmail.com](mailto:janindumalshan123@gmail.com)

---

## License

Licensed under the [MIT License](LICENSE).

