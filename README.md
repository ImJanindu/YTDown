# YTDown

> A sleek, minimalist glassmorphic web application for downloading **YouTube videos**, **Shorts**, **YouTube playlists**, **YouTube Music tracks**, and **YouTube Music playlists & albums**.

[![Version](https://img.shields.io/badge/Version-1.0.0-e11d48)](https://github.com/ImJanindu/YTDown)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-38BDF8?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-8b5cf6.svg)](LICENSE)

---

## Table of Contents

- [Overview & Design Philosophy](#overview--design-philosophy)
- [Features](#features)
- [Supported URL Matrix](#supported-url-matrix)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Complete Project Structure](#complete-project-structure)
- [Quick Start](#quick-start)
- [Configuration (`.env` & `cookies.txt`)](#configuration-env--cookiestxt)
- [API Reference](#api-reference)
- [Testing & Quality Checks](#testing--quality-checks)
- [Troubleshooting & Maintenance](#troubleshooting--maintenance)
- [Developer](#developer)
- [License](#license)

---

## Overview & Design Philosophy

**YTDown** is engineered around **minimalism and progressive disclosure**. Rather than overwhelming users with dense menus, format tables, and settings up front, the interface adapts dynamically in three focused stages:

1. **Stage 1 — Clean Input**: Displays a floating frosted-glass navigation bar (`YTDown`, `Guide`, `About`) and a single centered URL input box.
2. **Stage 2 — Auto-Detection & Quality Selection**: Automatically inspects the pasted URL, identifies whether it is a video, music track, or playlist, and reveals only the relevant video resolutions (`144p`–`4K`) or MP3 audio bitrates (`128`–`320 kbps`) with estimated file sizes.
3. **Stage 3 — Live Progress & Completion**: Streams real-time Server-Sent Events (SSE) showing smooth progress bars, downloaded/total storage size, transfer speed, time remaining (ETA), and `Downloading 1 of N` playlist tracking.

---

## Features

- **Minimalist Glassmorphic UI** — Frosted translucent surfaces (`backdrop-filter`), subtle specular borders, ambient aurora lighting, and tabular monospace telemetry (`JetBrains Mono`) so live numbers never jitter.
- **Intelligent Source Classification** — Distinguishes between standard YouTube and YouTube Music, single items and playlists, and offers a 1-click **Single / Full Playlist** toggle when pasting a watch link that carries `&list=`.
- **Dynamic Format & Size Estimation**:
  - **YouTube Music**: Automatically defaults to **MP3 Audio** (`320`, `256`, `192`, `128 kbps`) with embedded ID3 metadata tags and album artwork.
  - **YouTube Videos & Shorts**: Dynamically extracts genuinely available resolutions (`360p`, `480p`, `720p HD`, `1080p Full HD`, `1440p 2K`, `2160p 4K UHD`) with combined video+audio file size estimates, plus an instant **MP3 Audio** toggle.
- **Smooth Normalized Progress** — Normalizes multi-phase DASH downloads (video stream -> audio stream -> `FFmpeg` muxing / MP3 transcoding) so the progress bar never jumps backward.
- **Resilient Playlist Engine** — Displays item counts, a collapsible item-selection drawer, dual progress bars (current item + overall playlist), clean numbered filenames inside a dedicated subfolder, and graceful skipping of private or region-locked items without halting the queue.
- **Auto-Detected Runtime Tooling** — Automatically discovers `FFmpeg` (on `PATH` or WinGet install directories) and `Node.js`/`Deno` JS runtimes required by `yt-dlp` EJS signature solving.

---

## Supported URL Matrix

| Source Type | Example URL Patterns | Auto-Detected Kind | Default Format |
| :--- | :--- | :--- | :--- |
| **YouTube Video** | `youtube.com/watch?v=...`, `youtu.be/...`, `m.youtube.com/watch?v=...` | `video` | Video (`MP4`) |
| **YouTube Shorts / Live** | `youtube.com/shorts/...`, `youtube.com/live/...` | `video` | Video (`MP4`) |
| **YouTube Playlist** | `youtube.com/playlist?list=PL...` | `video_playlist` | Video (`MP4`) |
| **Video Inside Playlist** | `youtube.com/watch?v=...&list=PL...` | `video` *(with 1-click Full Playlist switch)* | Video (`MP4`) |
| **YouTube Music Song** | `music.youtube.com/watch?v=...` | `music` | Audio (`MP3`) |
| **YT Music Playlist / Album** | `music.youtube.com/playlist?list=...`, `music.youtube.com/browse/...` | `music_playlist` | Audio (`MP3`) |

---

## Architecture

```mermaid
flowchart LR
    UI["React 19 + Tailwind v4 Glass UI"]
    API["FastAPI Backend"]
    Det["URL Classifier"]
    Ana["yt-dlp + EJS Analyzer"]
    Mgr["Async Download Manager"]
    FF["FFmpeg 9+ (MP4 Mux / MP3 + Artwork)"]
    Disk["~/Downloads/YTDown"]

    UI -->|"POST /api/analyze"| API
    API --> Det --> Ana
    UI -->|"POST /api/downloads"| API
    API --> Mgr --> FF --> Disk
    Mgr -->|"SSE (/events): %, bytes, speed, ETA, i/N"| API --> UI
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript 5.8, Vite 6, Tailwind CSS v4, Lucide React Icons |
| **Backend** | Python 3.11+ (tested on 3.13), FastAPI, Uvicorn, Pydantic v2, `python-dotenv` |
| **Media Engine** | `yt-dlp[default]` (`yt-dlp-ejs`, `mutagen`), `FFmpeg` & `FFprobe`, `Node.js` JS runtime |
| **Testing** | `pytest`, `httpx` / FastAPI `TestClient`, TypeScript `tsc -b` |

---

## Complete Project Structure

```text
YTDown/
├── .env.example                             # Template for local environment variables (.env)
├── .gitattributes                           # Consistent cross-platform LF/CRLF line-ending rules
├── .gitignore                               # Ignores .venv, node_modules, dist, .env, and cookies
├── LICENSE                                  # MIT License (Copyright 2026 Janindu Malshan)
├── README.md                                # Project documentation, architecture, and setup guide
├── start.ps1                                # One-command Windows dev launcher (FastAPI + Vite)
│
├── backend/                                 # Python FastAPI media analysis & download service
│   ├── requirements.txt                     # Python dependencies (FastAPI, yt-dlp[default], pytest)
│   ├── app/
│   │   ├── __init__.py                      # Backend application package marker
│   │   ├── main.py                          # FastAPI entry point, CORS setup, and SPA static mount
│   │   ├── config.py                        # App/developer metadata, .env loader, FFmpeg & JS detection
│   │   ├── routers/
│   │   │   ├── __init__.py                  # API routers package marker
│   │   │   ├── system.py                    # GET /api/system/info (version, developer, runtime status)
│   │   │   ├── analyze.py                   # POST /api/analyze (URL detection & format extraction)
│   │   │   └── downloads.py                 # /api/downloads/* (start, SSE stream, cancel, file, folder)
│   │   ├── schemas/
│   │   │   ├── __init__.py                  # Pydantic schemas package marker
│   │   │   └── media.py                     # Request, response, playlist entry, and SSE event models
│   │   └── services/
│   │       ├── __init__.py                  # Core services package marker
│   │       ├── url_detector.py              # YouTube & YouTube Music URL validator and classifier
│   │       ├── analyzer.py                  # Async yt-dlp metadata, resolution, and size estimator
│   │       └── downloader.py                # Threaded yt-dlp worker, SSE broadcaster & playlist queue
│   └── tests/
│       ├── test_api.py                      # API contract, FFmpeg/runtime, and SSE integration tests
│       └── test_url_detector.py             # Parametrized URL classification & validation unit tests
│
└── frontend/                                # Minimalist glassmorphic React 19 + TypeScript SPA
    ├── index.html                           # HTML shell, custom SVG favicon, and Google Fonts
    ├── package.json                         # Frontend dependencies and dev/build/preview scripts
    ├── package-lock.json                    # Locked npm dependency tree
    ├── tsconfig.json                        # Root TypeScript project references
    ├── tsconfig.app.json                    # Strict TypeScript config for React application code
    ├── tsconfig.node.json                   # TypeScript config for Vite bundler config
    ├── vite.config.ts                       # Vite 6 config, Tailwind v4 plugin, and /api dev proxy
    └── src/
        ├── main.tsx                         # React DOM root mount
        ├── App.tsx                          # 3-stage state machine, SSE lifecycle, and modal wiring
        ├── vite-env.d.ts                    # Vite client TypeScript ambient declarations
        ├── styles/
        │   └── glass.css                    # Frosted glass surfaces, ambient orbs, and animations
        ├── types/
        │   └── media.ts                     # TypeScript interfaces mirroring backend schemas
        ├── services/
        │   └── api.ts                       # REST fetch wrappers and EventSource SSE subscriber
        ├── utils/
        │   └── formatters.ts                # File size (MB/GB), speed, ETA, and duration formatters
        └── components/
            ├── AmbientBackground.tsx        # Animated aurora orbs and subtle radial dot-grid canvas
            ├── Navbar.tsx                   # Floating glass top bar with brand, Guide, and About actions
            ├── UrlInputCard.tsx             # Stage 1 single URL input with clipboard paste & validation
            ├── MediaPreviewCard.tsx         # Stage 2 detected media summary, scope switch & CTA
            ├── QualitySelector.tsx          # Dynamic video resolution & MP3 bitrate option grid
            ├── PlaylistItemsDrawer.tsx      # Collapsible playlist track list with item checkboxes
            ├── DownloadProgressCard.tsx     # Stage 3 live progress bars, size, speed, ETA & controls
            ├── AboutModal.tsx               # App version, developer profile, social links & diagnostics
            └── InfoModal.tsx                # 3-step usage walkthrough and supported sources modal
```

---

## Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 20+** (used both to build the frontend and by `yt-dlp` to solve YouTube player JS challenges)
- **FFmpeg** (required for merging 1080p/4K DASH video+audio streams and encoding MP3 audio):
  - **Windows (WinGet):**
    ```powershell
    winget install --id Gyan.FFmpeg -e
    ```
  - **macOS (Homebrew):** `brew install ffmpeg`
  - **Ubuntu / Debian:** `sudo apt install ffmpeg`

### 1. Clone the Repository

```powershell
git clone https://github.com/ImJanindu/YTDown.git
cd YTDown
```

### 2. Set Up the Backend

**Windows (PowerShell):**

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

**macOS / Linux:**

```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt
```

### 3. Set Up the Frontend

```powershell
cd frontend
npm install
cd ..
```

### 4. Launch YTDown

#### Option A — Development Mode (Recommended on Windows)

Starts both the FastAPI backend (`127.0.0.1:8000`) and Vite HMR server (`localhost:5173`) in one command:

```powershell
.\start.ps1
```

Open **http://localhost:5173** in your browser.

#### Option B — Single-Port Production Mode (Cross-Platform)

Build the frontend once and let FastAPI serve both the UI and API from a single port:

```powershell
cd frontend
npm run build
cd ..\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** in your browser.

---

## Configuration (`.env` & `cookies.txt`)

YTDown automatically loads environment variables from `.env` in the project root (or `backend/.env`) on startup. Create your local config from the template:

```powershell
Copy-Item .env.example .env
```

| Variable | Description | Default |
| :--- | :--- | :--- |
| `YTDOWN_OUTPUT_DIR` | Directory where downloaded videos and playlists are saved. Playlists automatically get their own sanitized subfolder. | `~/Downloads/YTDown` |
| `YTDOWN_COOKIES_FILE` | Path to a Netscape-format `cookies.txt` file for YouTube authentication (supports absolute paths, `~`, or paths relative to the repo root). | *(unset)* |

### Exporting & Setting `cookies.txt`

If your network/ISP triggers YouTube's *"Sign in to confirm you're not a bot"* prompt or if you are downloading age-restricted / YouTube Music subscription content:

1. Open a fresh **Incognito / Private** browser window and sign in to `https://www.youtube.com`.
2. Navigate to `https://www.youtube.com/robots.txt` in that same tab.
3. Export cookies in **Netscape format** (`cookies.txt`) using a local exporter extension (see the official [yt-dlp cookie export guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies)).
4. **Close the Incognito / Private window immediately** so the browser does not rotate the exported session cookies.
5. Save the file **outside** the Git repository (e.g., `C:\Users\<YourName>\.ytdown\cookies.txt`) and point `.env` to it using single quotes on Windows:

```dotenv
YTDOWN_COOKIES_FILE='C:\Users\<YourName>\.ytdown\cookies.txt'
```

> **Security Warning:** Treat `cookies.txt` like an account credential. Both `.env` and `*cookies*.txt` are excluded in `.gitignore` — never commit or share them.

---

## API Reference

When the backend is running, interactive OpenAPI / Swagger documentation is available at `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/system/info` | Returns app version, developer metadata, `yt-dlp` version, `FFmpeg` readiness, and output directory. |
| `POST` | `/api/analyze` | Validates URL (`scope`: `"auto" \| "single" \| "playlist"`), detects media kind, and returns metadata, resolutions, MP3 bitrates, and playlist items. |
| `POST` | `/api/downloads` | Starts a background download job (`format_type`: `"video" \| "audio"`, `quality`, `is_playlist`, `selected_indices`) and returns `{ "job_id": "..." }`. |
| `GET` | `/api/downloads/{job_id}` | Returns the latest `DownloadProgressEvent` snapshot for a job. |
| `GET` | `/api/downloads/{job_id}/events` | **Server-Sent Events (`text/event-stream`)** real-time progress stream with 15s keepalive heartbeats. |
| `POST` | `/api/downloads/{job_id}/cancel` | Signals cancellation to the active `yt-dlp` hook and cleans up partial `.part` / `.ytdl` files. |
| `GET` | `/api/downloads/{job_id}/file` | Transfers a completed single file directly to the browser as an attachment. |
| `POST` | `/api/downloads/{job_id}/open-folder` | Opens and highlights the saved file or playlist directory in the OS file explorer. |

---

## Testing & Quality Checks

**Run Backend Unit & Integration Tests (`pytest`):**

```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m pytest -v
```

**Run Frontend TypeScript & Production Bundle Verification:**

```powershell
cd frontend
npm run build
```

---

## Troubleshooting & Maintenance

- **YouTube changes player signatures / extraction breaks**: YouTube updates its player scripts regularly. Upgrade `yt-dlp[default]` inside the virtual environment at any time:
  ```powershell
  backend\.venv\Scripts\python.exe -m pip install --upgrade "yt-dlp[default]"
  ```
- **`FFmpeg` shows "Not detected" in About modal**: Install `FFmpeg` (`winget install --id Gyan.FFmpeg -e`) or verify `ffmpeg` and `ffprobe` are on your system `PATH`, then restart YTDown.
- **Sign-in / bot verification error reappears later**: Exported YouTube cookies eventually expire; re-export a fresh `cookies.txt` from a private window and overwrite the file configured in `YTDOWN_COOKIES_FILE`.

---

## Developer

Designed & developed by **Janindu Malshan**

- **GitHub:** [github.com/imjanindu](https://github.com/imjanindu)
- **LinkedIn:** [linkedin.com/in/imjanindu](https://linkedin.com/in/imjanindu)
- **Email:** [janindumalshan123@gmail.com](mailto:janindumalshan123@gmail.com)
- **Repository:** [github.com/ImJanindu/YTDown](https://github.com/ImJanindu/YTDown)

---

## License

This project is licensed under the [MIT License](LICENSE).
