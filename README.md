# YTDown — Windows Desktop Application

> A sleek, minimalist glassmorphic **native Windows desktop application (`.exe`)** for downloading **YouTube videos**, **Shorts**, **YouTube playlists**, **YouTube Music tracks**, and **YouTube Music playlists & albums** — no browser tabs, no terminal windows, and no code required to run.

[![Version](https://img.shields.io/badge/Version-1.0.0-e11d48)](https://github.com/ImJanindu/YTDown/tree/feature/windows-app)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D4?logo=windows&logoColor=white)](https://github.com/ImJanindu/YTDown/tree/feature/windows-app)
[![WebView2](https://img.shields.io/badge/Shell-PyWebView%20%2B%20Edge%20WebView2-6366f1)](https://pywebview.flowrl.com/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20yt--dlp-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/UI-React%2019%20%2B%20Tailwind%20v4-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-8b5cf6.svg)](LICENSE)

> **Looking for the web / code-only source version without the Windows desktop app?**
> Switch to the [**`main` branch**](https://github.com/ImJanindu/YTDown/tree/main) to view the lightweight web-only codebase (`React + FastAPI`) without PyWebView or `.exe` packaging.

---

## Table of Contents

- [Desktop Highlights](#desktop-highlights)
- [Features](#features)
- [Supported URL Matrix](#supported-url-matrix)
- [Native Settings & Configuration](#native-settings--configuration)
- [Tech Stack](#tech-stack)
- [Complete Project Structure](#complete-project-structure)
- [Building the Native Windows `.exe`](#building-the-native-windows-exe)
- [Running from Source (Development)](#running-from-source-development)
- [API Reference](#api-reference)
- [Troubleshooting & Maintenance](#troubleshooting--maintenance)
- [Developer](#developer)
- [License](#license)

---

## Desktop Highlights

- **100% Zero-Dependency Windows Installer (`YTDown-Setup-1.0.0.exe`)** — Bundles `YTDown.exe`, **FFmpeg**, **FFprobe**, and the **Deno** JS runtime so end users need **no Python, no FFmpeg, and no Node.js** installed — just run the setup wizard and download immediately.
- **Hardware-Accelerated Glassmorphic UI** — Powered by Windows' native **Microsoft Edge WebView2 (Chromium)** runtime so every frosted glass blur (`backdrop-filter`), ambient animation, and real-time progress bar runs smoothly at 60 fps.
- **Zero Port Conflicts & Clean Exit** — Runs the embedded FastAPI backend in-process on an automatically allocated localhost port and shuts down cleanly the moment you close the window.
- **Native Windows Explorer Pickers** — Open **Settings** directly inside the app to choose your **Download Folder** and **YouTube `cookies.txt` file** using standard Windows Explorer dialogs.
- **Persistent User Settings & Logs** — Saves your configuration in `C:\Users\<YourUsername>\YTDown\config.json` and writes full diagnostic logs to `ytdown.log` while keeping UI errors concise. Always opens centered cleanly on your screen.

---

## Features

- **3-Stage Progressive Minimalism**:
  1. **Clean Input** — Opens with a floating glass top bar (`Settings`, `Guide`, `About`) and a single centered URL input box.
  2. **Auto-Detection & Quality Reveal** — Automatically identifies YouTube videos, Shorts, playlists, YouTube Music songs, and YouTube Music playlists/albums, revealing only the relevant resolutions or MP3 bitrates.
  3. **Live Progress & Playlist Tracker** — Streams real-time Server-Sent Events (SSE) with normalized progress bars, downloaded/total file size, transfer speed, time left (ETA), and `Downloading 1 of N` playlist tracking.
- **Dynamic Format & Size Estimation**:
  - **YouTube Music**: Automatically defaults to **MP3 Audio** (`320`, `256`, `192`, `128 kbps`) with embedded ID3 metadata tags and cover art.
  - **YouTube Videos & Shorts**: Dynamically extracts available resolutions (`360p` up to `1080p Full HD`, `1440p 2K`, and `2160p 4K UHD`) with combined video+audio size estimates, plus a 1-click **MP3 Audio** toggle.
- **Resilient Playlist Handling** — Collapsible track selection drawer, dual progress bars (current item + overall playlist), dedicated sanitized playlist subfolders, and automatic skipping of private or region-locked items.
- **Instant Local Access** — One-click **Open Folder** highlights the saved file or playlist folder directly in Windows File Explorer.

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

## Native Settings & Configuration

All desktop preferences are stored locally in your Windows user profile directory:

```text
C:\Users\<YourUsername>\YTDown\
├── config.json         # Persisted download folder & cookies file path
├── ytdown.log          # Full diagnostic logs (UI always shows concise errors)
└── webview_cache\      # Edge WebView2 local runtime cache
```

### Configuring Inside YTDown (No Editing Needed)

Click **Settings** in the top navigation bar:

1. **Download Folder** — Defaults automatically to `C:\Users\<YourUsername>\Downloads\YTDown`. Click **Browse...** to choose any folder via Windows Explorer, or click **Reset Default** anytime.
2. **YouTube Cookies File (`cookies.txt`)** — Optional and **unselected by default**. If your network triggers YouTube's *"Sign in to confirm you're not a bot"* prompt, export a Netscape-format `cookies.txt` from a private browser window (see the [yt-dlp cookie export guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies)), save it anywhere on your PC, and click **Select File...** in Settings. You can change or clear it freely anytime without restarting the app, and if the selected file is later moved or deleted, YTDown automatically clears the selection.

Example `config.json` generated automatically by YTDown:

```json
{
  "download_dir": "C:\\Users\\YourName\\Downloads\\YTDown",
  "cookies_file": null
}
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Desktop Shell & Packaging** | PyWebView 6 (Edge WebView2), PyInstaller 6, Pillow (multi-res `.ico`) |
| **Frontend UI** | React 19, TypeScript 5.8, Vite 6, Tailwind CSS v4, Lucide React Icons |
| **Embedded Backend** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Server-Sent Events (SSE) |
| **Media Engine** | `yt-dlp[default]` (`yt-dlp-ejs`, `mutagen`), `FFmpeg` & `FFprobe`, `Node.js` JS runtime |

---

## Complete Project Structure

```text
YTDown/
├── .env.example                             # Optional environment variable template (for dev mode)
├── .gitattributes                           # Cross-platform LF/CRLF line-ending rules
├── .gitignore                               # Excludes .venv, node_modules, dist, build, *.exe, .env, cookies
├── LICENSE                                  # MIT License (Copyright 2026 Janindu Malshan)
├── README.md                                # Windows desktop app documentation & build guide
├── build-exe.ps1                            # One-command builder producing standalone dist\YTDown.exe
├── build-installer.ps1                      # Compiles 100% zero-dependency Setup installer (YTDown + FFmpeg + Deno)
├── start.ps1                                # Development launcher (FastAPI hot-reload + Vite HMR)
│
├── installer/                               # Windows Setup Installer definition
│   └── YTDown.iss                           # Inno Setup 6 script (YTDown.exe, FFmpeg, FFprobe, Deno, Uninstaller)
│
├── desktop/                                 # Native Windows desktop wrapper & packaging config
│   ├── main.py                              # PyWebView Edge WebView2 shell, dark titlebar & embedded Uvicorn
│   ├── YTDown.spec                          # PyInstaller specification bundling UI, FastAPI, yt-dlp-ejs & WebView2
│   ├── fetch-runtimes.ps1                   # Downloads & caches portable FFmpeg essentials, FFprobe & Deno
│   ├── requirements.txt                     # Desktop runtime & packaging dependencies (PyWebView, PyInstaller, Pillow)
│   ├── generate_icon.py                     # Generates multi-resolution Windows .ico brand asset
│   └── assets/
│       └── ytdown.ico                       # Application & taskbar icon (16px–256px)
│
├── backend/                                 # Embedded FastAPI media analysis, settings & download service
│   ├── requirements.txt                     # Core backend dependencies (FastAPI, Uvicorn, yt-dlp[default])
│   └── app/
│       ├── __init__.py                      # Backend package marker
│       ├── main.py                          # FastAPI entry point, global error handlers & static SPA mount
│       ├── config.py                        # Persistent ~/YTDown/config.json, FFmpeg/JS detection & sanitizer
│       ├── routers/
│       │   ├── __init__.py                  # API routers package marker
│       │   ├── system.py                    # GET /api/system/info & POST /api/system/open-external
│       │   ├── settings.py                  # GET/PUT /api/settings & native Explorer browse endpoints
│       │   ├── analyze.py                   # POST /api/analyze (URL auto-detection & quality extraction)
│       │   └── downloads.py                 # /api/downloads/* (start, SSE stream, cancel, file, folder)
│       ├── schemas/
│       │   ├── __init__.py                  # Pydantic schemas package marker
│       │   └── media.py                     # Media, settings, dialog, and SSE progress event models
│       └── services/
│           ├── __init__.py                  # Core services package marker
│           ├── url_detector.py              # YouTube & YouTube Music URL validator and classifier
│           ├── analyzer.py                  # Async yt-dlp metadata, resolution & file size estimator
│           ├── dialogs.py                   # Native Windows Explorer folder & cookies file picker bridge
│           └── downloader.py                # Threaded yt-dlp download worker, SSE broadcaster & playlist queue
│
└── frontend/                                # Minimalist glassmorphic React 19 + TypeScript UI
    ├── index.html                           # HTML shell, custom SVG favicon, and Google Fonts
    ├── package.json                         # Frontend dependencies and dev/build scripts
    ├── package-lock.json                    # Locked npm dependency tree
    ├── tsconfig.json                        # Root TypeScript project references
    ├── tsconfig.app.json                    # Strict TypeScript config for React source
    ├── tsconfig.node.json                   # TypeScript config for Vite tooling
    ├── vite.config.ts                       # Vite 6 config, Tailwind v4 plugin & /api dev proxy
    └── src/
        ├── main.tsx                         # React DOM root mount
        ├── App.tsx                          # 3-stage UI state machine, SSE lifecycle & modal orchestration
        ├── vite-env.d.ts                    # Vite client ambient type declarations
        ├── styles/
        │   └── glass.css                    # Frosted glass surfaces, ambient orbs & animations
        ├── types/
        │   └── media.ts                     # TypeScript interfaces mirroring backend API schemas
        ├── services/
        │   └── api.ts                       # REST client, UI error sanitizer & EventSource SSE subscriber
        ├── utils/
        │   └── formatters.ts                # File size (MB/GB), speed, duration & ETA formatters
        └── components/
            ├── AmbientBackground.tsx        # Animated aurora orbs & radial dot-grid backdrop
            ├── Navbar.tsx                   # Floating glass top bar (Settings, Guide, About)
            ├── UrlInputCard.tsx             # Stage 1 single URL input with clipboard paste & alerts
            ├── MediaPreviewCard.tsx         # Stage 2 media summary, scope switch & Start Download CTA
            ├── QualitySelector.tsx          # Dynamic video resolution & MP3 bitrate selector grid
            ├── PlaylistItemsDrawer.tsx      # Collapsible playlist item checklist drawer
            ├── DownloadProgressCard.tsx     # Stage 3 live progress bars, file size, ETA, speed & actions
            ├── SettingsModal.tsx            # Native Explorer folder/cookies pickers & live config saving
            ├── AboutModal.tsx               # App version, developer links & runtime diagnostics modal
            └── InfoModal.tsx                # 3-step usage guide & supported sources modal
```

---

## Building the Native Windows `.exe`

> Build outputs (`dist/`, `build/`, `*.exe`) are excluded from Git via `.gitignore` so the repository stays clean.

### Prerequisites

- **Windows 10 / 11** (Edge WebView2 Runtime is built into Windows 11 and modern Windows 10)
- **Python 3.11+**
- **Node.js 20+** (used for building the frontend and by `yt-dlp` for YouTube player JS solving)
- **FFmpeg** (for merging 1080p/4K DASH streams and encoding MP3 audio):
  ```powershell
  winget install --id Gyan.FFmpeg -e
  ```

### 1. Clone the Desktop Branch

```powershell
git clone -b feature/windows-app https://github.com/ImJanindu/YTDown.git
cd YTDown
```

### 2. Install Backend, Desktop & Frontend Dependencies

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r desktop\requirements.txt

cd frontend
npm install
cd ..
```

### 3. Build `YTDown.exe`

```powershell
.\build-exe.ps1
```

This builds the optimized React bundle, embeds the custom Windows icon, and packages the standalone executable at:

```text
dist\YTDown.exe
```

**Optional zero-dependency portable build (bundles FFmpeg, FFprobe & Deno in `dist\bin\`):**

```powershell
.\build-exe.ps1 -IncludeRuntimes
```

This downloads compact portable `ffmpeg.exe`, `ffprobe.exe`, and `deno.exe` into `dist\bin\`, which `YTDown.exe` automatically detects at runtime.

### 4. Build the 100% Zero-Dependency Windows Installer (`YTDown-Setup-1.0.0.exe`)

By default, `build-installer.ps1` packages `YTDown.exe` together with **FFmpeg essentials**, **FFprobe**, and **Deno** into a self-contained Windows Setup wizard (Start Menu & optional Desktop shortcuts, license screen, and Add/Remove Programs uninstaller) — **end users do not need to install Python, FFmpeg, or Node.js**:

1. Install **Inno Setup 6**:
   ```powershell
   winget install --id JRSoftware.InnoSetup -e
   ```
2. Compile the self-contained installer:
   ```powershell
   .\build-installer.ps1
   ```

The setup executable is generated at:

```text
dist\installer\YTDown-Setup-1.0.0.exe
```

Optional flags:
- `-RebuildExe` — rebuilds `dist\YTDown.exe` before compiling the installer.
- `-RefreshRuntimes` — re-downloads the latest portable FFmpeg & Deno binaries instead of reusing the `build\portable-bin\` cache.
- `-Lite` — builds a smaller `YTDown-Setup-1.0.0-Lite.exe` without bundled FFmpeg/Deno.

---

## Running from Source (Development)

- **Run native desktop window directly from source:**
  ```powershell
  cd frontend; npm run build; cd ..
  backend\.venv\Scripts\python.exe desktop\main.py
  ```
- **Run web hot-reload dev servers (FastAPI + Vite):**
  ```powershell
  .\start.ps1
  ```
  Then open **http://localhost:5173**.

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/system/info` | App version, developer info, `yt-dlp` version, `FFmpeg` readiness, cookies status, and desktop mode flag. |
| `POST` | `/api/system/open-external` | Safely opens `https://`, `http://`, or `mailto:` links in the default OS browser/mail client. |
| `GET` | `/api/settings` | Reads persisted user settings from `~/YTDown/config.json`. |
| `PUT` | `/api/settings` | Validates and saves updated download folder and/or `cookies.txt` path to `~/YTDown/config.json`. |
| `POST` | `/api/settings/browse-folder` | Opens the native Windows Explorer folder picker dialog and returns the selected path. |
| `POST` | `/api/settings/browse-cookies` | Opens the native Windows Explorer file picker dialog for `cookies.txt`. |
| `POST` | `/api/analyze` | Auto-detects URL kind (`video`, `music`, `video_playlist`, `music_playlist`) and returns available qualities. |
| `POST` | `/api/downloads` | Starts an async download job and returns `{ "job_id": "..." }`. |
| `GET` | `/api/downloads/{job_id}/events` | Server-Sent Events (`text/event-stream`) live progress stream. |
| `POST` | `/api/downloads/{job_id}/cancel` | Cancels an active download and removes temporary `.part` files. |
| `GET` | `/api/downloads/{job_id}/file` | Transfers a completed single file directly. |
| `POST` | `/api/downloads/{job_id}/open-folder` | Opens and highlights the downloaded file or playlist folder in Windows Explorer. |

---

## Troubleshooting & Maintenance

- **Check full diagnostic logs**: All raw `yt-dlp`, `FFmpeg`, and server logs are written to `C:\Users\<YourUsername>\YTDown\ytdown.log` while the UI stays clean and concise.
- **YouTube requests sign-in verification**: Export a fresh Netscape `cookies.txt` from an Incognito/Private browser window, then open **Settings -> Select File...** inside YTDown and save.
- **Updating `yt-dlp` before rebuilding `YTDown.exe`**:
  ```powershell
  backend\.venv\Scripts\python.exe -m pip install --upgrade "yt-dlp[default]"
  .\build-exe.ps1
  ```
- **FFmpeg shows "Not detected" in About**: Install FFmpeg (`winget install --id Gyan.FFmpeg -e`) or place `ffmpeg.exe` and `ffprobe.exe` in a `bin\` folder next to `YTDown.exe`.

---

## Developer

Designed & developed by **Janindu Malshan**

- **GitHub:** [github.com/imjanindu](https://github.com/imjanindu)
- **LinkedIn:** [linkedin.com/in/imjanindu](https://linkedin.com/in/imjanindu)
- **Email:** [janindumalshan123@gmail.com](mailto:janindumalshan123@gmail.com)
- **Web / Code-Only Source (`main` branch):** [github.com/ImJanindu/YTDown/tree/main](https://github.com/ImJanindu/YTDown/tree/main)

---

## License

This project is licensed under the [MIT License](LICENSE).
