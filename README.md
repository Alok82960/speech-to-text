---
title: Speech to Text
emoji: 🎙️
colorFrom: blue
colorTo: pink
sdk: gradio
sdk_version: 6.14.0
app_file: app.py
pinned: false
license: mit
short_description: Free, private speech-to-text in 99 languages
---

# Speech to Text

> Turn voice into text in 99 languages — offline, private, free.

[![Open in HF Spaces](https://img.shields.io/badge/🤗-Open%20in%20Spaces-blue)](https://huggingface.co/spaces/Alok82960/speech-to-text)
[![GitHub](https://img.shields.io/badge/GitHub-source-181717?logo=github)](https://github.com/Alok82960/speech-to-text)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A clean, deployable web app that converts speech to text using OpenAI's
Whisper model (via Faster-Whisper). Upload audio or video, or record from
your microphone. Runs fully offline after the first model download.

![Sky × Magenta theme](assets/logo.svg)

## Features

- 📁 Upload any audio/video file (mp3, wav, m4a, flac, ogg, mp4, mov, webm, mkv, …)
- 🎤 Record directly from your microphone
- 🌍 99 languages with auto-detection or manual override
- 🔁 Translate any language to English
- ⏱ Timestamped segments
- 💾 Export to TXT, SRT, VTT, DOCX, and PDF
- 🕘 Per-session transcript history
- 🔒 100% offline after first model download
- 🎨 Sky × magenta gradient website UI with logo + nav

## Limits

- Max file size: 500 MB
- Max duration: 2 hours

## Quick start (local)

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open <http://localhost:7860>.

> **Windows ffmpeg install:** `winget install --id=Gyan.FFmpeg -e` then
> reopen your terminal so PATH refreshes.

## Project structure

```
.
├── app.py              # Gradio website UI + handlers
├── transcriber.py      # Faster-Whisper wrapper
├── exporters.py        # TXT / SRT / VTT / DOCX / PDF builders
├── utils.py            # Validation, timestamps, helpers
├── assets/
│   ├── logo.svg        # Site logo (used in nav)
│   └── favicon.svg     # Browser tab icon
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── README.md
├── .gitignore
└── transcripts/        # Auto-created. All exports land here.
```

## Deployment

### Option 1: Hugging Face Spaces (free, easiest)

1. Create a free account at <https://huggingface.co>
2. Click **New Space**, pick **Gradio** as the SDK, name it `speech-to-text`
3. In your Space repo, upload all files in this folder (or use git push)
4. The YAML front-matter at the top of this README is read by Spaces and
   configures the title, theme colors, and SDK automatically
5. Spaces installs `requirements.txt` and launches `app.py` automatically

> The free tier has limited CPU. Switch the default model from `small`
> to `base` in `app.py` for faster transcription on a free Space.

### Option 2: Docker (any host)

Build and run locally:

```cmd
docker build -t speech-to-text .
docker run -p 7860:7860 speech-to-text
```

Open <http://localhost:7860>.

Push the image to any container host: AWS ECS, Google Cloud Run, Azure
Container Apps, Fly.io, Railway, Render, etc.

### Option 3: Render / Railway

1. Push this repo to GitHub
2. Connect Render or Railway to the repo
3. They will auto-detect the Dockerfile and deploy
4. Set the start command to `python app.py` if not auto-detected
5. Expose port `7860` (or set `PORT` env var; the app respects it)

## Branding

The site uses two SVG assets:

- `assets/logo.svg` — full microphone + soundwaves logo, used in the navbar
- `assets/favicon.svg` — square gradient mic icon, used as browser tab icon

Both are gradient-themed (sky `#0ea5e9` → magenta `#c026d3`). Edit the
SVGs directly to customize colors or replace with your own brand.

## Model sizes

| Model   | Size    | Approx RAM | Speed (CPU) | Accuracy   |
|---------|---------|-----------:|-------------|------------|
| tiny    | 75 MB   | ~1 GB      | very fast   | okay       |
| base    | 145 MB  | ~1 GB      | fast        | good       |
| small   | 480 MB  | ~2 GB      | medium      | very good  |
| medium  | 1.5 GB  | ~5 GB      | slow        | great      |

## Troubleshooting

- **"ffmpeg not found"** — install ffmpeg and reopen your terminal
- **First run is slow** — the model is being downloaded, watch the terminal
- **Out of memory** — switch to a smaller model from the dropdown
- **Microphone blocked** — browsers block mic on insecure origins.
  `localhost` works; for remote, serve over HTTPS

## License

MIT
