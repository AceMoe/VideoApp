# VideoApp (Windows Desktop)

VideoApp is a local Windows desktop application that converts a script into a narrated stock-footage video. It uses:

- **Frontend:** Electron + React
- **Backend:** FastAPI (Python)
- **Video rendering:** FFmpeg
- **Semantic matching:** sentence-transformers (`all-MiniLM-L6-v2`)
- **Stock providers:** Pixabay + Pexels APIs
- **Caching:** local file cache for search results and downloaded clips

## Features

1. Paste script text and split into sentences using `.` delimiter only.
2. Search Pixabay and Pexels for each sentence.
3. Score clips using semantic similarity, keyword overlap, resolution preference, and duration threshold.
4. Review sentence-to-clip matches and manually replace/re-search.
5. Render final 1920x1080 / 30fps MP4 with transitions and optional narration mix.
6. Export `project.json` containing sentence, clip, score, and timing metadata.

## Project structure

```text
backend/
  app/
    api/routes.py
    services/
      pixabay_service.py
      pexels_service.py
      matching_service.py
      alignment_service.py
      render_service.py
      cache_manager.py
    utils/sentence_parser.py
    main.py
  tests/
frontend/
  electron/
  src/
```

## Prerequisites (Windows)

- Python 3.10+
- Node.js 18+
- FFmpeg installed and available in PATH

### Install FFmpeg on Windows

- Download FFmpeg static build from the official site.
- Extract to a folder such as `C:\ffmpeg`.
- Add `C:\ffmpeg\bin` to your **System PATH**.
- Verify:

```powershell
ffmpeg -version
```

## Environment variables

Set API keys in your shell/environment. **Do not hardcode keys in code.**

### PowerShell (current session)

```powershell
$env:PIXABAY_API_KEY="<your_pixabay_key>"
$env:PEXELS_API_KEY="<your_pexels_key>"
```

### Persisted (User variables)

```powershell
setx PIXABAY_API_KEY "<your_pixabay_key>"
setx PEXELS_API_KEY "<your_pexels_key>"
```

Open a new terminal after using `setx`.

## Backend setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Frontend (Electron + React) setup

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

This launches Vite + Electron.

## Workflow in app

1. Paste script.
2. (Optional) set narration audio path.
3. (Optional) upload transcript `.txt`.
4. Pick output folder.
5. Click **Generate** to auto-match clips.
6. Use **Re-search** or **Select alternative** as needed.
7. Click **Render Final Video** to export MP4 + `project.json`.

## API endpoints

- `GET /api/health`
- `POST /api/parse`
- `POST /api/search-match`
- `POST /api/render`

## Testing

```powershell
cd backend
pytest
```

Includes unit tests for:

- sentence parsing
- similarity scoring
- clip selection

## Notes

- Search and download artifacts are cached under `cache/`.
- Download retries are built in for rendering.
- If transcript alignment tooling (Whisper) is not installed, duration estimation fallback is used.
